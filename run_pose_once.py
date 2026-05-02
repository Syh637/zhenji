#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial.transform import Rotation as R

ROOT = "/home/ubuntu/Desktop/zhenji"
VLG_ROOT = "/home/ubuntu/Desktop/zhenji/Vision-Language-Grasping"

if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
if VLG_ROOT not in sys.path:
    sys.path.insert(0, VLG_ROOT)

from grasp_pose_server import (  # noqa: E402
    DEFAULT_CALIB,
    DEFAULT_COMMAND,
    DEFAULT_DEBUG_DIR,
    DEFAULT_MODEL,
    DEFAULT_VILG_CKPT,
    GraspService,
)


def q_xyzw_to_rotmat(quat_xyzw: np.ndarray) -> np.ndarray:
    x, y, z, w = quat_xyzw.astype(np.float64).tolist()
    n = np.sqrt(x * x + y * y + z * z + w * w)
    if n < 1e-12:
        raise ValueError("无效四元数: 范数过小")
    x, y, z, w = x / n, y / n, z / n, w / n
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ],
        dtype=np.float64,
    )


def quat_multiply_xyzw(q1: np.ndarray, q2: np.ndarray) -> np.ndarray:
    x1, y1, z1, w1 = q1.tolist()
    x2, y2, z2, w2 = q2.tolist()
    return np.array(
        [
            w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
            w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
            w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
            w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
        ],
        dtype=np.float64,
    )


def parse_vec3_csv(text: str) -> np.ndarray:
    vals = [float(v.strip()) for v in text.split(",") if v.strip()]
    if len(vals) != 3:
        raise ValueError(f"向量参数应为3个数: {text}")
    vec = np.array(vals, dtype=np.float64)
    n = float(np.linalg.norm(vec))
    if n < 1e-12:
        raise ValueError("向量参数不能为零向量")
    return vec / n


def enforce_camera_above_by_wrist3_flip(grasp_pose_xyz_quat: list, cam_side_tool: np.ndarray):
    arr = np.array(grasp_pose_xyz_quat, dtype=np.float64).reshape(-1)
    if arr.size != 7:
        raise ValueError(f"grasp_pose_xyz_quat 长度错误: {arr.size}, 期望7")

    pos = arr[:3]
    quat = arr[3:]
    rot_m = q_xyzw_to_rotmat(quat)
    cam_side_base = rot_m @ cam_side_tool
    cam_side_z = float(cam_side_base[2])
    if cam_side_z >= 0.0:
        return [float(v) for v in arr], False, cam_side_z

    # Gripper is symmetric around approach axis: wrist3 flip = rotate 180° about tool Z.
    qz_pi = np.array([0.0, 0.0, 1.0, 0.0], dtype=np.float64)
    quat_flipped = quat_multiply_xyzw(quat, qz_pi)
    out = np.concatenate([pos, quat_flipped])
    return [float(v) for v in out], True, cam_side_z


def apply_tool_install_compensation(
    grasp_pose_xyz_quat: list,
    tcp_offset_m: float = 0.25,
    tool_z_spin_deg: float = 90.0,
):
    arr = np.array(grasp_pose_xyz_quat, dtype=np.float64).reshape(-1)
    if arr.size != 7:
        raise ValueError(f"grasp_pose_xyz_quat 长度错误: {arr.size}, 期望7")

    pos = arr[:3]
    quat = arr[3:]
    rot_m = q_xyzw_to_rotmat(quat)

    # 1) Translate along tool -Z (gripper extension compensation).
    tool_z = rot_m[:, 2]
    pos_adj = pos - float(tcp_offset_m) * tool_z

    # 2) Rotate around tool Z (wrist3 axis) to match gripper installation phase.
    rot_spin = R.from_euler("z", float(tool_z_spin_deg), degrees=True).as_matrix()
    rot_adj = rot_m @ rot_spin
    quat_adj = R.from_matrix(rot_adj).as_quat()  # xyzw

    out = np.concatenate([pos_adj, quat_adj])
    return [float(v) for v in out]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run one-shot grasp pose inference from local rgb/depth files")
    parser.add_argument("--photo-dir", required=True, help="Folder containing rgb.png and depth.npy")
    parser.add_argument(
        "--tcp-pose",
        default="0.445687,0.080006,0.671245,-1.756121,2.590865,0.007840",
        help="UR TCP pose at capture time: x,y,z,rx,ry,rz (m,rad)",
    )
    parser.add_argument(
        "--camera-side-tool",
        type=str,
        default="1,0,0",
        help="相机相对TCP的安装方向(工具坐标系向量 x,y,z)，用于判断相机在上/下，默认1,0,0",
    )
    parser.add_argument(
        "--disable-auto-wrist3-flip",
        action="store_true",
        help="禁用自动手腕3翻转逻辑（默认启用）",
    )
    parser.add_argument("--undistort", type=int, default=1, choices=[0, 1], help="是否做去畸变: 1开启, 0关闭")
    parser.add_argument("--depth-scale", type=float, default=0.001, help="深度缩放, 默认0.001(毫米->米)")
    parser.add_argument("--tcp-offset-m", type=float, default=0.25, help="沿工具轴 -Z 方向偏移(米)")
    parser.add_argument("--tool-z-spin-deg", type=float, default=90.0, help="绕工具轴Z旋转角度(度)")
    parser.add_argument("--disable-vilg", action="store_true", help="Disable ViLG/CLIP and use fallback selection")
    parser.add_argument("--output", default="", help="Optional output json path")
    args = parser.parse_args()

    rgb_path = os.path.join(args.photo_dir, "rgb.png")
    depth_path = os.path.join(args.photo_dir, "depth.npy")

    if not os.path.exists(rgb_path):
        raise FileNotFoundError(f"rgb not found: {rgb_path}")
    if not os.path.exists(depth_path):
        raise FileNotFoundError(f"depth not found: {depth_path}")

    rgb = cv2.imread(rgb_path, cv2.IMREAD_COLOR)
    if rgb is None:
        raise RuntimeError(f"failed to read image: {rgb_path}")
    depth = np.load(depth_path)

    svc = GraspService(
        model_path=DEFAULT_MODEL,
        calib_path=DEFAULT_CALIB,
        command_path=DEFAULT_COMMAND,
        debug_dir=DEFAULT_DEBUG_DIR,
        vilg_ckpt=DEFAULT_VILG_CKPT,
        enable_vilg=(not args.disable_vilg),
    )

    out = svc.infer(
        rgb,
        depth,
        params={
            "transform_mode": "eye_in_hand",
            "tcp_pose": args.tcp_pose,
            "undistort": str(args.undistort),
            "depth_scale": str(args.depth_scale),
        },
    )

    pose = list(out["grasp_pose_xyz_quat"])  # [x,y,z,qx,qy,qz,qw]
    cam_side_tool = parse_vec3_csv(args.camera_side_tool)
    if args.disable_auto_wrist3_flip:
        pose_used = pose
        flipped = False
        cam_side_z = None
    else:
        pose_used, flipped, cam_side_z = enforce_camera_above_by_wrist3_flip(pose, cam_side_tool)

    pose_final = apply_tool_install_compensation(
        pose_used,
        tcp_offset_m=args.tcp_offset_m,
        tool_z_spin_deg=args.tool_z_spin_deg,
    )

    rotvec = R.from_quat(pose_final[3:]).as_rotvec()
    pose_urx = [
        pose_final[0],
        pose_final[1],
        pose_final[2],
        float(rotvec[0]),
        float(rotvec[1]),
        float(rotvec[2]),
    ]
    pose_urx_one_line = "[" + ", ".join(f"{v:.15f}" for v in pose_urx) + "]"

    # Draw grasp point on image (projected from selected 3D grasp pose).
    grasp_pixel = None
    marked_image_path = ""
    chosen_key = out.get("chosen_object_key")
    dets = out.get("detected_objects", {}) or {}
    debug_image_path = out.get("debug_image", "")
    uv = out.get("grasp_pixel_uv")
    if isinstance(uv, (list, tuple)) and len(uv) == 2:
        u = int(round(float(uv[0])))
        v = int(round(float(uv[1])))
        grasp_pixel = [u, v]

        draw_path = debug_image_path if (isinstance(debug_image_path, str) and os.path.exists(debug_image_path)) else rgb_path
        draw_img = cv2.imread(str(draw_path), cv2.IMREAD_COLOR)
        if draw_img is not None:
            cv2.circle(draw_img, (u, v), 8, (0, 0, 255), -1)
            cv2.circle(draw_img, (u, v), 18, (0, 255, 255), 2)
            cv2.putText(
                draw_img,
                f"grasp: ({u}, {v})",
                (max(10, u + 10), max(25, v - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2,
            )
            marked_image_path = str(Path(args.photo_dir) / "grasp_point_marked.png")
            cv2.imwrite(marked_image_path, draw_img)

    result = {
        "photo_dir": args.photo_dir,
        "command": out.get("command"),
        "transform_source": out.get("transform_source"),
        "base_cam_translation_m": out.get("base_cam_translation_m"),
        "pose_m_quat_raw": pose,
        "pose_m_quat_used": pose_used,
        "pose_m_quat_final": pose_final,
        "auto_wrist3_flip_applied": flipped,
        "camera_side_base_z": cam_side_z,
        "tcp_offset_m_applied": float(args.tcp_offset_m),
        "tool_z_spin_deg_applied": float(args.tool_z_spin_deg),
        "pose_m_urx_rotvec_final": pose_urx,
        "pose_m_urx_rotvec_final_one_line": pose_urx_one_line,
        "action_idx": out.get("action_idx"),
        "num_grasp_candidates": out.get("num_grasp_candidates"),
        "chosen_object_key": out.get("chosen_object_key"),
        "debug_image": out.get("debug_image"),
        "used_intrinsics": out.get("used_intrinsics"),
        "grasp_pixel": grasp_pixel,
        "grasp_point_marked_image": marked_image_path,
    }

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

    print(pose_urx_one_line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
