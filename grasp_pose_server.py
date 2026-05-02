#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Grasp pose service (Ubuntu side) for Windows over Tailscale.

Main pipeline (adapted to follow test.py grasp generation idea):
1) Receive rgb/depth from Windows.
2) Read language command from /home/ubuntu/Desktop/zhenji/mingling.txt.
3) Build point cloud from rgb/depth + intrinsics + extrinsics.
4) Use Graspnet.grasp_detection(...) to generate grasp poses.
5) Select a grasp pose using command-target matching against YOLO detections.
6) Return grasp pose JSON to Windows (HTTP response).

API:
- GET  /health
- POST /infer  (multipart/form-data)

POST files:
- rgb: rgb image file (.png/.jpg)
- depth: depth npy file (.npy)

Optional form fields:
- fx, fy, cx, cy
- k1, k2, p1, p2, k3
- depth_scale (default 0.001)
- conf (YOLO conf, default 0.35)
- undistort (1/0, default 1)
- callback_url (optional, POST result JSON to this URL)
"""

import argparse
import cgi
import io
import json
import os
import re
from types import SimpleNamespace
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
import open3d as o3d
import torch
from PIL import Image
from scipy.spatial.transform import Rotation as R
from torchvision.transforms import CenterCrop, Compose, Normalize, Resize, ToTensor
from ultralytics import YOLO

ROOT = "/home/ubuntu/Desktop/zhenji"
VLG_ROOT = os.path.join(ROOT, "Vision-Language-Grasping")
SCRIPTS_DIR = os.path.join(VLG_ROOT, "scripts")

import sys

if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from grasp_detetor import Graspnet  # noqa: E402
from models.vilg_sac import ViLG  # noqa: E402

DEFAULT_MODEL = "/home/ubuntu/Desktop/zhenji/runs/detect/runs/detect/train_zhenji/weights/best.pt"
DEFAULT_CALIB = "/home/ubuntu/Desktop/zhenji/3D_txt"
DEFAULT_COMMAND = "/home/ubuntu/Desktop/zhenji/mingling.txt"
DEFAULT_DEBUG_DIR = "/home/ubuntu/Desktop/zhenji/grasp_server_debug"
DEFAULT_VILG_CKPT = "/home/ubuntu/Desktop/zhenji/Vision-Language-Grasping/pretrained_model/sac_checkpoint_2026-03-28_18-18-10_1499.pth"


class GraspService:
    def __init__(
        self,
        model_path: str,
        calib_path: str,
        command_path: str,
        debug_dir: str,
        vilg_ckpt: str,
        enable_vilg: bool,
    ):
        self.model_path = model_path
        self.calib_path = calib_path
        self.command_path = command_path
        self.debug_dir = debug_dir
        self.vilg_ckpt = vilg_ckpt
        self.enable_vilg = enable_vilg
        os.makedirs(self.debug_dir, exist_ok=True)

        if not os.path.exists(self.model_path):
            raise FileNotFoundError(f"模型不存在: {self.model_path}")
        if not os.path.exists(self.calib_path):
            raise FileNotFoundError(f"标定文件不存在: {self.calib_path}")
        if not os.path.exists(self.command_path):
            raise FileNotFoundError(f"命令文件不存在: {self.command_path}")

        self.yolo = YOLO(self.model_path)
        self.graspnet = Graspnet()
        self.t_calib, self.r_calib = self._load_calib_pose(self.calib_path)
        self.agent = None
        self.agent_device = None
        if self.enable_vilg:
            self.agent, self.agent_device = self._build_vilg_agent(self.vilg_ckpt)

    @staticmethod
    def _build_vilg_agent(ckpt_path: str):
        if not os.path.exists(ckpt_path):
            raise FileNotFoundError(f"ViLG checkpoint 不存在: {ckpt_path}")

        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        args = SimpleNamespace(
            device=device,
            evaluate=True,
            width=512,
            layers=1,
            heads=8,
            hidden_size=256,
            lr=0.0003,
        )
        agent = ViLG(grasp_dim=7, args=args)
        ckpt = torch.load(ckpt_path, map_location=device)
        agent.vilg_fusion.load_state_dict(ckpt["feature_state_dict"])
        agent.policy.load_state_dict(ckpt["policy_state_dict"])
        agent.critic.load_state_dict(ckpt["critic_state_dict"])
        agent.critic_target.load_state_dict(ckpt["critic_target_state_dict"])
        agent.vilg_fusion.eval()
        agent.policy.eval()
        agent.critic.eval()
        agent.critic_target.eval()
        return agent, device

    @staticmethod
    def _load_calib_pose(calib_path: str) -> Tuple[np.ndarray, np.ndarray]:
        """
        Parse 6 numbers: x,y,z,rx,ry,rz
        Assumption used in this project: xyz in mm, rpy in degree (xyz Euler)
        """
        txt = open(calib_path, "r", encoding="utf-8").read().strip()
        vals = [float(v.strip()) for v in txt.replace("\n", ",").split(",") if v.strip()]
        if len(vals) < 6:
            raise ValueError(f"标定参数数量不足(需要6个): {vals}")

        x_mm, y_mm, z_mm, rx_deg, ry_deg, rz_deg = vals[:6]
        t_base_cam = np.array([x_mm, y_mm, z_mm], dtype=np.float64) / 1000.0
        r_base_cam = R.from_euler("xyz", [rx_deg, ry_deg, rz_deg], degrees=True).as_matrix()
        return t_base_cam, r_base_cam

    @staticmethod
    def _read_image(rgb_bytes: bytes) -> np.ndarray:
        arr = np.frombuffer(rgb_bytes, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("无法解码 rgb 图片")
        return img

    @staticmethod
    def _read_depth(depth_bytes: bytes) -> np.ndarray:
        depth = np.load(io.BytesIO(depth_bytes), allow_pickle=False)
        if depth.ndim != 2:
            raise ValueError(f"depth.npy 维度错误: {depth.shape}")
        return depth.astype(np.float32)

    @staticmethod
    def _safe_float(params: Dict[str, str], key: str, default: float) -> float:
        v = params.get(key, None)
        if v is None or str(v).strip() == "":
            return default
        return float(v)

    @staticmethod
    def _undistort_rgb_depth(
        rgb: np.ndarray,
        depth: np.ndarray,
        fx: float,
        fy: float,
        cx: float,
        cy: float,
        k1: float,
        k2: float,
        p1: float,
        p2: float,
        k3: float,
    ) -> Tuple[np.ndarray, np.ndarray, float, float, float, float]:
        h, w = rgb.shape[:2]
        K = np.array([[fx, 0.0, cx], [0.0, fy, cy], [0.0, 0.0, 1.0]], dtype=np.float64)
        D = np.array([k1, k2, p1, p2, k3], dtype=np.float64)
        newK, _ = cv2.getOptimalNewCameraMatrix(K, D, (w, h), 0, (w, h))
        map1, map2 = cv2.initUndistortRectifyMap(K, D, None, newK, (w, h), cv2.CV_32FC1)
        rgb_u = cv2.remap(rgb, map1, map2, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        depth_u = cv2.remap(depth, map1, map2, interpolation=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT)
        return (
            rgb_u,
            depth_u,
            float(newK[0, 0]),
            float(newK[1, 1]),
            float(newK[0, 2]),
            float(newK[1, 2]),
        )

    @staticmethod
    def _normalize_text(s: str) -> str:
        s = s.lower().strip()
        s = s.replace("_", " ")
        s = re.sub(r"\s+", " ", s)
        return s

    def _read_command(self) -> str:
        cmd = open(self.command_path, "r", encoding="utf-8").read().strip()
        if not cmd:
            cmd = "grasp"
        return cmd

    def _extract_target_from_command(self, cmd: str, class_names: List[str]) -> Optional[str]:
        cmd_n = self._normalize_text(cmd)
        # Prefer exact class name hits
        for c in class_names:
            cn = self._normalize_text(c)
            if cn and cn in cmd_n:
                return c
        return None

    @staticmethod
    def _parse_pose6_csv(s: str) -> np.ndarray:
        vals = [float(v.strip()) for v in s.replace("\n", ",").split(",") if v.strip()]
        if len(vals) != 6:
            raise ValueError(f"pose6 参数应为6个数，当前: {vals}")
        return np.array(vals, dtype=np.float64)

    @staticmethod
    def _pose6_ur_to_matrix(pose6: np.ndarray) -> np.ndarray:
        """
        UR pose: [x,y,z,rx,ry,rz], where r* is rotation vector (rad).
        """
        T = np.eye(4, dtype=np.float64)
        T[:3, 3] = pose6[:3]
        T[:3, :3] = R.from_rotvec(pose6[3:]).as_matrix()
        return T

    def _resolve_base_cam_transform(self, params: Dict[str, str]) -> Tuple[np.ndarray, np.ndarray, str]:
        """
        Transform selection:
        - mode=fixed (default): use 3D_txt as base_T_cam.
        - mode=eye_in_hand: use base_T_tcp (from tcp_pose) * tcp_T_cam (from 3D_txt).
        """
        mode = params.get("transform_mode", "fixed").strip().lower()
        if mode not in {"fixed", "eye_in_hand"}:
            mode = "fixed"

        if mode == "fixed":
            return self.t_calib.copy(), self.r_calib.copy(), "fixed(base_T_cam from 3D_txt)"

        tcp_pose_str = params.get("tcp_pose", "").strip()
        if not tcp_pose_str:
            raise ValueError("eye_in_hand 模式需要 tcp_pose，格式: x,y,z,rx,ry,rz (m,rad)")

        tcp_pose = self._parse_pose6_csv(tcp_pose_str)
        T_base_tcp = self._pose6_ur_to_matrix(tcp_pose)

        # 3D_txt interpreted as tcp_T_cam: xyz(mm), rpy(deg, xyz)
        T_tcp_cam = np.eye(4, dtype=np.float64)
        T_tcp_cam[:3, :3] = self.r_calib
        T_tcp_cam[:3, 3] = self.t_calib

        T_base_cam = T_base_tcp @ T_tcp_cam
        return T_base_cam[:3, 3], T_base_cam[:3, :3], "eye_in_hand(base_T_tcp * tcp_T_cam)"

    @staticmethod
    def _cam_to_base(p_cam: np.ndarray, r_base_cam: np.ndarray, t_base_cam: np.ndarray) -> np.ndarray:
        return (r_base_cam @ p_cam.reshape(3, 1)).reshape(3) + t_base_cam

    @staticmethod
    def _preprocess_for_vilg(
        bbox_images: List[np.ndarray],
        bbox_positions: List[List[float]],
        grasp_pose_set: List[np.ndarray],
        patch_size: int = 32,
    ):
        transform = Compose(
            [
                Resize((patch_size, patch_size), interpolation=Image.BICUBIC),
                CenterCrop((patch_size, patch_size)),
                lambda image: image.convert("RGB"),
                ToTensor(),
                Normalize((0.48145466, 0.4578275, 0.40821073), (0.26862954, 0.26130258, 0.27577711)),
            ]
        )

        remain_bboxes = []
        remain_positions = []
        for i in range(len(bbox_images)):
            if bbox_images[i].shape[0] >= 15 and bbox_images[i].shape[1] >= 15:
                remain_bboxes.append(bbox_images[i])
                remain_positions.append(bbox_positions[i])

        bboxes = None
        for img in remain_bboxes:
            pil_img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
            w, h = pil_img.size
            if w >= h:
                canvas = Image.new(mode="RGB", size=(w, w))
                canvas.paste(pil_img, box=(0, (w - h) // 2))
            else:
                canvas = Image.new(mode="RGB", size=(h, h))
                canvas.paste(pil_img, box=((h - w) // 2, 0))
            tensor = transform(canvas).unsqueeze(0)
            bboxes = tensor if bboxes is None else torch.cat((bboxes, tensor), dim=0)
        if bboxes is not None:
            bboxes = bboxes.unsqueeze(0).to(dtype=torch.float32)

        pos_bboxes = None
        for p in remain_positions:
            t = torch.from_numpy(np.array(p, dtype=np.float32)).unsqueeze(0)
            pos_bboxes = t if pos_bboxes is None else torch.cat((pos_bboxes, t), dim=0)
        if pos_bboxes is not None:
            pos_bboxes = pos_bboxes.unsqueeze(0).to(dtype=torch.float32)

        grasps = None
        for g in grasp_pose_set:
            t = torch.from_numpy(np.array(g, dtype=np.float32)).unsqueeze(0)
            grasps = t if grasps is None else torch.cat((grasps, t), dim=0)
        if grasps is not None:
            grasps = grasps.unsqueeze(0).to(dtype=torch.float32)

        return remain_bboxes, bboxes, pos_bboxes, grasps

    def _build_pointcloud(
        self,
        rgb: np.ndarray,
        depth: np.ndarray,
        fx: float,
        fy: float,
        cx: float,
        cy: float,
        depth_scale: float,
        r_base_cam: np.ndarray,
        t_base_cam: np.ndarray,
    ) -> o3d.geometry.PointCloud:
        h, w = depth.shape
        xs, ys = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))

        z = depth * depth_scale
        valid = np.isfinite(z) & (z > 1e-6)

        x = (xs - cx) * z / fx
        y = (ys - cy) * z / fy

        pts_cam = np.stack([x[valid], y[valid], z[valid]], axis=1).astype(np.float64)
        pts_base = (r_base_cam @ pts_cam.T).T + t_base_cam.reshape(1, 3)

        cols = rgb[valid].astype(np.float64) / 255.0

        pcd = o3d.geometry.PointCloud()
        pcd.points = o3d.utility.Vector3dVector(pts_base)
        pcd.colors = o3d.utility.Vector3dVector(cols)
        return pcd

    def _median_3d_in_bbox(
        self,
        depth: np.ndarray,
        box_xyxy: np.ndarray,
        fx: float,
        fy: float,
        cx: float,
        cy: float,
        depth_scale: float,
        r_base_cam: np.ndarray,
        t_base_cam: np.ndarray,
    ) -> Optional[np.ndarray]:
        h, w = depth.shape
        x1, y1, x2, y2 = box_xyxy.astype(np.int32).tolist()
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w - 1, x2), min(h - 1, y2)
        if x2 <= x1 or y2 <= y1:
            return None

        crop = depth[y1 : y2 + 1, x1 : x2 + 1]
        valid = np.isfinite(crop) & (crop > 0)
        if np.count_nonzero(valid) < 20:
            return None

        ys, xs = np.where(valid)
        ds = crop[ys, xs]
        d_med = float(np.median(ds))

        keep = np.abs(ds - d_med) < max(1e-6, 0.02 * abs(d_med))
        if np.count_nonzero(keep) < 10:
            keep = np.ones_like(ds, dtype=bool)

        u = int(np.round(np.median(xs[keep] + x1)))
        v = int(np.round(np.median(ys[keep] + y1)))
        z = float(np.median(ds[keep])) * depth_scale

        p_cam = np.array([(u - cx) * z / fx, (v - cy) * z / fy, z], dtype=np.float64)
        return self._cam_to_base(p_cam, r_base_cam, t_base_cam)

    def _build_object_poses_from_yolo(
        self,
        rgb: np.ndarray,
        depth: np.ndarray,
        fx: float,
        fy: float,
        cx: float,
        cy: float,
        depth_scale: float,
        conf: float,
        r_base_cam: np.ndarray,
        t_base_cam: np.ndarray,
    ) -> Tuple[Dict[str, np.ndarray], Dict[str, Dict], List[np.ndarray], List[List[float]], List[str]]:
        """
        Build object_poses for Graspnet.assign_grasp_pose, using YOLO detections as object center hints.
        """
        det_meta: Dict[str, Dict] = {}
        object_poses: Dict[str, np.ndarray] = {}
        bbox_images: List[np.ndarray] = []
        bbox_positions: List[List[float]] = []
        object_keys: List[str] = []

        pred = self.yolo.predict(source=rgb, conf=conf, verbose=False)
        if len(pred) == 0 or pred[0].boxes is None or len(pred[0].boxes) == 0:
            return object_poses, det_meta, bbox_images, bbox_positions, object_keys

        res = pred[0]
        boxes = res.boxes.xyxy.cpu().numpy()
        confs = res.boxes.conf.cpu().numpy()
        clss = res.boxes.cls.cpu().numpy().astype(np.int32)

        for i in range(len(boxes)):
            p_base = self._median_3d_in_bbox(
                depth,
                boxes[i],
                fx,
                fy,
                cx,
                cy,
                depth_scale,
                r_base_cam,
                t_base_cam,
            )
            if p_base is None:
                continue

            cls_name = str(res.names[int(clss[i])])
            key = f"{cls_name}_{i}"
            T = np.eye(4, dtype=np.float32)
            T[:3, 3] = p_base.astype(np.float32)
            object_poses[key] = T
            object_keys.append(key)
            bbox_positions.append([float(p_base[0]), float(p_base[1]), float(p_base[2])])

            x1, y1, x2, y2 = boxes[i].astype(np.int32).tolist()
            h, w = rgb.shape[:2]
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(w - 1, x2), min(h - 1, y2)
            if x2 > x1 and y2 > y1:
                bbox_images.append(rgb[y1 : y2 + 1, x1 : x2 + 1].copy())
            else:
                bbox_images.append(rgb.copy())
            det_meta[key] = {
                "class": cls_name,
                "conf": float(confs[i]),
                "bbox_xyxy": boxes[i].tolist(),
                "center_base_m": p_base.tolist(),
            }

        return object_poses, det_meta, bbox_images, bbox_positions, object_keys

    @staticmethod
    def _choose_grasp(
        grasp_pose_set: List[np.ndarray],
        grasp_pose_dict: Dict[str, Optional[List[np.ndarray]]],
        det_meta: Dict[str, Dict],
        command: str,
    ) -> Tuple[np.ndarray, str]:
        # Try target class from command first
        target = None
        cmd_n = command.lower()
        for k, meta in det_meta.items():
            c = str(meta.get("class", "")).lower().replace("_", " ")
            if c and c in cmd_n:
                target = k
                break

        if target is not None:
            poses = grasp_pose_dict.get(target, None)
            if poses:
                return np.array(poses[0], dtype=np.float64), target

        # Fallback: first object with available grasp
        for k, poses in grasp_pose_dict.items():
            if poses:
                return np.array(poses[0], dtype=np.float64), k

        # Final fallback: first global candidate
        if len(grasp_pose_set) > 0:
            return np.array(grasp_pose_set[0], dtype=np.float64), "fallback_global"

        raise RuntimeError("Graspnet 未产生可用抓取位姿")

    @staticmethod
    def _quat_xyzw_to_mm_deg_pose(grasp_pose: np.ndarray) -> List[float]:
        x_m, y_m, z_m = grasp_pose[:3].tolist()
        qx, qy, qz, qw = grasp_pose[3:].tolist()
        euler = R.from_quat([qx, qy, qz, qw]).as_euler("xyz", degrees=True)
        return [x_m * 1000.0, y_m * 1000.0, z_m * 1000.0, float(euler[0]), float(euler[1]), float(euler[2])]

    @staticmethod
    def _post_callback(callback_url: str, payload: Dict) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            callback_url,
            data=data,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as _:
            pass

    @staticmethod
    def _project_base_point_to_image(
        p_base: np.ndarray,
        r_base_cam: np.ndarray,
        t_base_cam: np.ndarray,
        fx: float,
        fy: float,
        cx: float,
        cy: float,
    ) -> Optional[List[float]]:
        p_cam = (r_base_cam.T @ (p_base.reshape(3) - t_base_cam.reshape(3)).reshape(3, 1)).reshape(3)
        z = float(p_cam[2])
        if z <= 1e-9 or (not np.isfinite(z)):
            return None
        u = fx * float(p_cam[0]) / z + cx
        v = fy * float(p_cam[1]) / z + cy
        if (not np.isfinite(u)) or (not np.isfinite(v)):
            return None
        return [float(u), float(v)]

    def infer(self, rgb: np.ndarray, depth: np.ndarray, params: Dict[str, str]) -> Dict:
        h, w = rgb.shape[:2]
        if depth.shape != (h, w):
            depth = cv2.resize(depth, (w, h), interpolation=cv2.INTER_NEAREST)

        # camera intrinsics (user provided)
        fx = self._safe_float(params, "fx", 2804.961432)
        fy = self._safe_float(params, "fy", 2804.936594)
        cx = self._safe_float(params, "cx", 1488.010840)
        cy = self._safe_float(params, "cy", 1121.107682)

        # distortion
        k1 = self._safe_float(params, "k1", 0.0828946)
        k2 = self._safe_float(params, "k2", -0.0807318)
        p1 = self._safe_float(params, "p1", -0.0005195)
        p2 = self._safe_float(params, "p2", 0.0007512)
        k3 = self._safe_float(params, "k3", 0.0)

        depth_scale = self._safe_float(params, "depth_scale", 0.001)
        conf = self._safe_float(params, "conf", 0.35)
        undistort = params.get("undistort", "1").strip() != "0"
        callback_url = params.get("callback_url", "").strip()
        t_base_cam, r_base_cam, tf_source = self._resolve_base_cam_transform(params)

        if undistort:
            rgb, depth, fx, fy, cx, cy = self._undistort_rgb_depth(
                rgb=rgb,
                depth=depth,
                fx=fx,
                fy=fy,
                cx=cx,
                cy=cy,
                k1=k1,
                k2=k2,
                p1=p1,
                p2=p2,
                k3=k3,
            )

        command = self._read_command()

        # Build scene point cloud in base frame
        full_pcd = self._build_pointcloud(
            rgb, depth, fx, fy, cx, cy, depth_scale, r_base_cam, t_base_cam
        )

        # Build pseudo object poses from YOLO detections
        object_poses, det_meta, bbox_images, bbox_positions, object_keys = self._build_object_poses_from_yolo(
            rgb=rgb,
            depth=depth,
            fx=fx,
            fy=fy,
            cx=cx,
            cy=cy,
            depth_scale=depth_scale,
            conf=conf,
            r_base_cam=r_base_cam,
            t_base_cam=t_base_cam,
        )

        # If no detections, provide one scene center anchor to avoid empty object list.
        if len(object_poses) == 0:
            pts = np.asarray(full_pcd.points)
            if pts.shape[0] == 0:
                raise RuntimeError("输入深度无有效点，无法生成点云")
            center = np.median(pts, axis=0)
            T = np.eye(4, dtype=np.float32)
            T[:3, 3] = center.astype(np.float32)
            object_poses = {"scene_0": T}
            det_meta = {"scene_0": {"class": "scene", "conf": 1.0, "bbox_xyxy": [0, 0, w - 1, h - 1], "center_base_m": center.tolist()}}
            bbox_images = [rgb.copy()]
            bbox_positions = [[float(center[0]), float(center[1]), float(center[2])]]
            object_keys = ["scene_0"]

        # Core grasp generation path: same family as test.py (Graspnet)
        grasp_pose_set, grasp_pose_dict, _ = self.graspnet.grasp_detection(full_pcd, object_poses)
        if len(grasp_pose_set) == 0:
            raise RuntimeError("Graspnet 未产生候选抓取位姿")

        # ViLG/CLIP selection path (test.py-like): grasp candidates are selected by agent.select_action(...)
        clip_probs = None
        action_idx = None
        chosen_key = "from_vilg"
        if self.enable_vilg and self.agent is not None:
            _, bboxes_t, pos_bboxes_t, grasps_t = self._preprocess_for_vilg(
                bbox_images=bbox_images,
                bbox_positions=bbox_positions,
                grasp_pose_set=grasp_pose_set,
                patch_size=32,
            )
            if bboxes_t is None or pos_bboxes_t is None or grasps_t is None:
                raise RuntimeError("ViLG 预处理失败: bbox/position/grasp 为空，无法按 test.py 方式选动作")

            with torch.no_grad():
                _, action_idx, clip_probs, _ = self.agent.select_action(
                    bboxes_t,
                    pos_bboxes_t,
                    command,
                    grasps_t,
                    evaluate=True,
                )
            action_idx = int(max(0, min(action_idx, len(grasp_pose_set) - 1)))
        else:
            # Optional fallback only when ViLG disabled explicitly.
            grasp_pose, chosen_key = self._choose_grasp(grasp_pose_set, grasp_pose_dict, det_meta, command)

        if action_idx is not None:
            grasp_pose = np.array(grasp_pose_set[action_idx], dtype=np.float64)
            # map selected grasp back to nearest object key for visualization
            gp = grasp_pose[:3]
            best_key = None
            best_dist = float("inf")
            for k, v in object_poses.items():
                d = float(np.linalg.norm(gp - v[:3, 3]))
                if d < best_dist:
                    best_dist = d
                    best_key = k
            chosen_key = best_key or "from_vilg"

        pose_mm_deg = self._quat_xyzw_to_mm_deg_pose(grasp_pose)
        grasp_pixel_uv = self._project_base_point_to_image(
            p_base=np.array(grasp_pose[:3], dtype=np.float64),
            r_base_cam=r_base_cam,
            t_base_cam=t_base_cam,
            fx=fx,
            fy=fy,
            cx=cx,
            cy=cy,
        )

        # Debug image
        debug = rgb.copy()
        for k, m in det_meta.items():
            x1, y1, x2, y2 = map(int, m["bbox_xyxy"])
            cls_name = str(m["class"])
            color = (0, 255, 0) if k == chosen_key else (255, 0, 0)
            cv2.rectangle(debug, (x1, y1), (x2, y2), color, 2)
            cv2.putText(debug, f"{k}:{cls_name}", (x1, max(16, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        if grasp_pixel_uv is not None:
            u, v = int(round(grasp_pixel_uv[0])), int(round(grasp_pixel_uv[1]))
            if 0 <= u < w and 0 <= v < h:
                cv2.circle(debug, (u, v), 8, (0, 0, 255), -1)
                cv2.circle(debug, (u, v), 18, (0, 255, 255), 2)
                cv2.putText(
                    debug,
                    f"grasp: ({u}, {v})",
                    (max(10, u + 10), max(25, v - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 255),
                    2,
                )

        ts = time.strftime("%Y%m%d_%H%M%S")
        debug_path = os.path.join(self.debug_dir, f"debug_grasp_{ts}.png")
        cv2.imwrite(debug_path, debug)

        out = {
            "ok": True,
            "command": command,
            "chosen_object_key": chosen_key,
            "grasp_pose_xyz_quat": grasp_pose.tolist(),
            "pose_mm_deg": pose_mm_deg,
            "num_grasp_candidates": int(len(grasp_pose_set)),
            "num_detected_objects": int(len(det_meta)),
            "detected_objects": det_meta,
            "action_idx": action_idx,
            "clip_probs": clip_probs.tolist() if clip_probs is not None else None,
            "debug_image": debug_path,
            "grasp_pixel_uv": grasp_pixel_uv,
            "used_intrinsics": {
                "fx": fx,
                "fy": fy,
                "cx": cx,
                "cy": cy,
                "k1": k1,
                "k2": k2,
                "p1": p1,
                "p2": p2,
                "k3": k3,
                "depth_scale": depth_scale,
                "undistort": undistort,
            },
            "transform_source": tf_source,
            "base_cam_translation_m": [float(t_base_cam[0]), float(t_base_cam[1]), float(t_base_cam[2])],
        }

        # Optional push to Windows callback endpoint
        if callback_url:
            try:
                self._post_callback(callback_url, out)
                out["callback"] = {"ok": True, "url": callback_url}
            except Exception as exc:
                out["callback"] = {"ok": False, "url": callback_url, "error": str(exc)}

        return out


class GraspRequestHandler(BaseHTTPRequestHandler):
    service: GraspService = None  # type: ignore

    def _write_json(self, code: int, payload: Dict):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self._write_json(200, {"ok": True, "service": "grasp_pose_server", "mode": "graspnet"})
            return
        self._write_json(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        if self.path != "/infer":
            self._write_json(404, {"ok": False, "error": "not found"})
            return

        ctype = self.headers.get("Content-Type", "")
        if "multipart/form-data" not in ctype:
            self._write_json(400, {"ok": False, "error": "Content-Type 必须是 multipart/form-data"})
            return

        try:
            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={
                    "REQUEST_METHOD": "POST",
                    "CONTENT_TYPE": ctype,
                },
            )

            if "rgb" not in form or "depth" not in form:
                self._write_json(400, {"ok": False, "error": "缺少文件字段 rgb 或 depth"})
                return

            rgb_bytes = form["rgb"].file.read()
            depth_bytes = form["depth"].file.read()

            params: Dict[str, str] = {}
            for k in [
                "fx",
                "fy",
                "cx",
                "cy",
                "k1",
                "k2",
                "p1",
                "p2",
                "k3",
                "depth_scale",
                "conf",
                "undistort",
                "callback_url",
                "transform_mode",
                "tcp_pose",
            ]:
                if k in form:
                    params[k] = form[k].value

            rgb = self.service._read_image(rgb_bytes)
            depth = self.service._read_depth(depth_bytes)
            out = self.service.infer(rgb, depth, params)
            self._write_json(200, out)

        except Exception as exc:
            self._write_json(500, {"ok": False, "error": str(exc)})


def main():
    parser = argparse.ArgumentParser(description="Ubuntu grasp pose HTTP service (Graspnet mode)")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="listen host")
    parser.add_argument("--port", type=int, default=8765, help="listen port")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL, help="YOLO model path")
    parser.add_argument("--calib", type=str, default=DEFAULT_CALIB, help="calibration file path")
    parser.add_argument("--command", type=str, default=DEFAULT_COMMAND, help="language command file path")
    parser.add_argument("--debug-dir", type=str, default=DEFAULT_DEBUG_DIR, help="debug image output dir")
    parser.add_argument("--vilg-ckpt", type=str, default=DEFAULT_VILG_CKPT, help="ViLG checkpoint path")
    parser.add_argument("--disable-vilg", action="store_true", help="Disable ViLG/CLIP action selection")
    args = parser.parse_args()

    service = GraspService(
        model_path=args.model,
        calib_path=args.calib,
        command_path=args.command,
        debug_dir=args.debug_dir,
        vilg_ckpt=args.vilg_ckpt,
        enable_vilg=(not args.disable_vilg),
    )
    GraspRequestHandler.service = service

    server = ThreadingHTTPServer((args.host, args.port), GraspRequestHandler)
    print(f"[INFO] Grasp service listening on {args.host}:{args.port}")
    print(f"[INFO] Command file: {args.command}")
    print(f"[INFO] health: GET /health")
    print(f"[INFO] infer : POST /infer (multipart: rgb, depth)")
    server.serve_forever()


if __name__ == "__main__":
    main()
