#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import json
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Dict, List, Tuple
from urllib import request

import numpy as np

# Ensure local python-urx is used first.
SCRIPT_DIR = Path(__file__).resolve().parent
URX_REPO = SCRIPT_DIR / "python-urx"
if str(URX_REPO) not in sys.path:
    sys.path.insert(0, str(URX_REPO))

import urx  # noqa: E402


PHOTO_TCP_POSE = [0.445687, 0.080006, 0.671245, -1.756121, 2.590865, 0.007840]
PHOTO_JOINTS_RAD = [2.922901, -2.029841, 1.929136, -1.474284, -1.552700, 0.159016]

PLACE_TCP_POSE = [0.667770, -0.529765, 0.386473, 1.581953, -2.608581, -0.057825]
PLACE_JOINTS_RAD = [2.277133, -1.223687, 1.672625, -1.967505, -1.647106, -0.380400]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "完整流程: 到拍照点 -> 拍照 -> Ubuntu推理 -> 抓取位姿运动 -> 手动闭合夹爪"
            " -> 放置 -> 手动打开夹爪 -> 回拍照点"
        )
    )
    parser.add_argument("--robot-ip", default="192.168.1.103", help="UR机械臂IP")
    parser.add_argument("--ubuntu-host", default="100.111.227.65", help="Ubuntu服务IP/主机名")
    parser.add_argument("--ubuntu-port", type=int, default=8765, help="grasp_pose_server 端口")
    parser.add_argument(
        "--capture-bat",
        default=str(SCRIPT_DIR / "run_capture_windows.bat"),
        help="拍照批处理路径",
    )
    parser.add_argument(
        "--photo-dir",
        default=str(SCRIPT_DIR / "photo"),
        help="拍照输出根目录(包含时间戳子目录)",
    )
    parser.add_argument("--tcp-offset-m", type=float, default=0.075, help="夹爪长度偏移(米)")
    parser.add_argument(
        "--offset-sign",
        type=float,
        default=-1.0,
        help="沿抓取姿态工具Z轴偏移方向: -1 表示沿 -Z 偏移",
    )
    parser.add_argument("--movej-acc", type=float, default=0.1, help="movej 加速度 (原默认0.5的20%)")
    parser.add_argument("--movej-vel", type=float, default=0.05, help="movej 速度 (原默认0.25的20%)")
    parser.add_argument("--movel-acc", type=float, default=0.04, help="movel 加速度 (原默认0.2的20%)")
    parser.add_argument("--movel-vel", type=float, default=0.02, help="movel 速度 (原默认0.1的20%)")
    parser.add_argument("--connect-sleep", type=float, default=0.3, help="连接后等待秒数")
    parser.add_argument(
        "--grasp-pose-xyz-quat",
        type=str,
        default="",
        help='直接指定抓取位姿(JSON数组): 例如 "[x,y,z,qx,qy,qz,qw]"',
    )
    parser.add_argument(
        "--test-grasp-only",
        action="store_true",
        help="仅测试到抓取位姿并暂停，不执行放置流程",
    )
    parser.add_argument(
        "--skip-photo-movej",
        action="store_true",
        help="跳过先回拍照点的 movej，直接从当前位置继续",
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
    parser.add_argument(
        "--pose-m-urx-rotvec-final",
        type=str,
        default="",
        help='直接指定最终TCP位姿(JSON数组): 例如 "[x,y,z,rx,ry,rz]"',
    )
    parser.add_argument(
        "--vertical-up-only-m",
        type=float,
        default=0.0,
        help="仅从当前位姿做基坐标Z方向竖直上移(米)。非0时优先执行并结束。",
    )
    return parser.parse_args()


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


def rotmat_to_rotvec(rot_m: np.ndarray) -> np.ndarray:
    # Convert rotation matrix to axis-angle (UR expects rx, ry, rz rotation vector).
    tr = float(np.trace(rot_m))
    c = max(-1.0, min(1.0, (tr - 1.0) * 0.5))
    angle = np.arccos(c)
    if angle < 1e-9:
        return np.zeros(3, dtype=np.float64)

    s = np.sin(angle)
    if abs(s) < 1e-9:
        vals, vecs = np.linalg.eigh((rot_m + np.eye(3)) * 0.5)
        axis = vecs[:, int(np.argmax(vals))]
        axis = axis / (np.linalg.norm(axis) + 1e-12)
    else:
        axis = np.array(
            [rot_m[2, 1] - rot_m[1, 2], rot_m[0, 2] - rot_m[2, 0], rot_m[1, 0] - rot_m[0, 1]],
            dtype=np.float64,
        ) / (2.0 * s)
    return axis * angle


def rotvec_to_rotmat(rotvec: np.ndarray) -> np.ndarray:
    rv = np.array(rotvec, dtype=np.float64).reshape(-1)
    if rv.size != 3:
        raise ValueError(f"rotvec 长度错误: {rv.size}, 期望3")
    angle = float(np.linalg.norm(rv))
    if angle < 1e-12:
        return np.eye(3, dtype=np.float64)
    axis = rv / angle
    x, y, z = axis.tolist()
    K = np.array(
        [
            [0.0, -z, y],
            [z, 0.0, -x],
            [-y, x, 0.0],
        ],
        dtype=np.float64,
    )
    I = np.eye(3, dtype=np.float64)
    return I + np.sin(angle) * K + (1.0 - np.cos(angle)) * (K @ K)


def compute_tcp_pose_with_offset(
    grasp_pose_xyz_quat: List[float],
    tcp_offset_m: float,
    offset_sign: float,
) -> List[float]:
    arr = np.array(grasp_pose_xyz_quat, dtype=np.float64).reshape(-1)
    if arr.size != 7:
        raise ValueError(f"grasp_pose_xyz_quat 长度错误: {arr.size}, 期望7")

    pos = arr[:3]
    quat = arr[3:]
    rot_m = q_xyzw_to_rotmat(quat)
    tool_z = rot_m[:, 2]
    tcp_pos = pos + (offset_sign * tcp_offset_m) * tool_z
    rotvec = rotmat_to_rotvec(rot_m)
    return [float(v) for v in np.concatenate([tcp_pos, rotvec])]


def parse_vec3_csv(text: str) -> np.ndarray:
    vals = [float(v.strip()) for v in text.split(",") if v.strip()]
    if len(vals) != 3:
        raise ValueError(f"向量参数应为3个数: {text}")
    vec = np.array(vals, dtype=np.float64)
    n = float(np.linalg.norm(vec))
    if n < 1e-12:
        raise ValueError("向量参数不能为零向量")
    return vec / n


def enforce_camera_above_by_wrist3_flip(grasp_pose_xyz_quat: List[float], cam_side_tool: np.ndarray) -> Tuple[List[float], bool, float]:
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

    # Rotate 180 degrees about tool Z (equivalent to wrist3 flip).
    qz_pi = np.array([0.0, 0.0, 1.0, 0.0], dtype=np.float64)
    quat_flipped = quat_multiply_xyzw(quat, qz_pi)
    out = np.concatenate([pos, quat_flipped])
    return [float(v) for v in out], True, cam_side_z


def enforce_camera_above_on_tcp_pose(tcp_pose_xyz_rotvec: List[float], cam_side_tool: np.ndarray) -> Tuple[List[float], bool, float]:
    arr = np.array(tcp_pose_xyz_rotvec, dtype=np.float64).reshape(-1)
    if arr.size != 6:
        raise ValueError(f"TCP pose 长度错误: {arr.size}, 期望6")
    pos = arr[:3]
    rotvec = arr[3:]
    rot_m = rotvec_to_rotmat(rotvec)
    cam_side_base = rot_m @ cam_side_tool
    cam_side_z = float(cam_side_base[2])
    if cam_side_z >= 0.0:
        return [float(v) for v in arr], False, cam_side_z

    rz_pi = np.diag([-1.0, -1.0, 1.0])  # rotate 180deg about tool Z
    rot_m_flipped = rot_m @ rz_pi
    rotvec_flipped = rotmat_to_rotvec(rot_m_flipped)
    out = np.concatenate([pos, rotvec_flipped])
    return [float(v) for v in out], True, cam_side_z


def build_multipart_form_data(fields: Dict[str, str], files: Dict[str, Tuple[str, bytes, str]]) -> Tuple[bytes, str]:
    boundary = "----CodexBoundary" + uuid.uuid4().hex
    chunks: List[bytes] = []

    for name, value in fields.items():
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"))
        chunks.append(str(value).encode("utf-8"))
        chunks.append(b"\r\n")

    for name, (filename, content, mime) in files.items():
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(
            (
                f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
                f"Content-Type: {mime}\r\n\r\n"
            ).encode("utf-8")
        )
        chunks.append(content)
        chunks.append(b"\r\n")

    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(chunks)
    content_type = f"multipart/form-data; boundary={boundary}"
    return body, content_type


def post_infer(
    ubuntu_host: str,
    ubuntu_port: int,
    rgb_path: Path,
    depth_path: Path,
    tcp_pose_xyz_rotvec: List[float],
) -> Dict:
    url = f"http://{ubuntu_host}:{ubuntu_port}/infer"
    with open(rgb_path, "rb") as f:
        rgb_bytes = f.read()
    with open(depth_path, "rb") as f:
        depth_bytes = f.read()

    if len(tcp_pose_xyz_rotvec) != 6:
        raise ValueError(f"tcp_pose_xyz_rotvec 长度错误: {len(tcp_pose_xyz_rotvec)}")
    tcp_pose_text = ",".join(f"{float(v):.15f}" for v in tcp_pose_xyz_rotvec)

    body, content_type = build_multipart_form_data(
        fields={
            "transform_mode": "eye_in_hand",
            "tcp_pose": tcp_pose_text,
        },
        files={
            "rgb": (rgb_path.name, rgb_bytes, "image/png"),
            "depth": (depth_path.name, depth_bytes, "application/octet-stream"),
        },
    )
    req = request.Request(url=url, data=body, method="POST")
    req.add_header("Content-Type", content_type)
    req.add_header("Content-Length", str(len(body)))
    with request.urlopen(req, timeout=120) as resp:
        data = resp.read().decode("utf-8")
    return json.loads(data)


def wait_server_health(ubuntu_host: str, ubuntu_port: int, timeout_s: float = 8.0) -> bool:
    url = f"http://{ubuntu_host}:{ubuntu_port}/health"
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


def run_capture(capture_bat: str) -> None:
    print(f"[STEP] 执行拍照: {capture_bat}")
    proc = subprocess.run(["cmd", "/c", capture_bat], check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"拍照失败, 返回码: {proc.returncode}")


def latest_capture(photo_dir: Path) -> Tuple[Path, Path, Path]:
    if not photo_dir.exists():
        raise FileNotFoundError(f"拍照目录不存在: {photo_dir}")
    subdirs = [p for p in photo_dir.iterdir() if p.is_dir()]
    if not subdirs:
        raise RuntimeError(f"拍照目录下没有时间戳子目录: {photo_dir}")
    latest = max(subdirs, key=lambda p: p.stat().st_mtime)
    rgb = latest / "rgb.png"
    depth = latest / "depth.npy"
    if not rgb.exists() or not depth.exists():
        raise FileNotFoundError(f"最新目录缺少 rgb/depth: {latest}")
    return latest, rgb, depth


def pause_for_user(prompt: str) -> None:
    try:
        input(prompt)
    except EOFError:
        print("[WARN] 非交互终端，跳过等待输入。")


def main() -> None:
    args = parse_args()

    if (not args.pose_m_urx_rotvec_final.strip()) and (not Path(args.capture_bat).exists()):
        raise FileNotFoundError(f"未找到拍照脚本: {args.capture_bat}")

    print("[INFO] 连接机械臂...")
    robot = urx.Robot(args.robot_ip)
    try:
        if args.connect_sleep > 0:
            time.sleep(args.connect_sleep)

        if abs(float(args.vertical_up_only_m)) > 1e-12:
            cur = robot.getl()
            target = list(cur)
            target[2] = float(target[2]) + float(args.vertical_up_only_m)
            print(f"[INFO] 当前 TCP pose: {cur}")
            print(f"[INFO] 仅竖直上移 {args.vertical_up_only_m:.3f} m")
            print(f"[INFO] 目标 TCP pose: {target}")
            print("[STEP] movel 纯竖直上移")
            robot.movel(target, acc=args.movel_acc, vel=args.movel_vel, wait=True)
            print("[DONE] 竖直上移完成。")
            return

        if args.skip_photo_movej:
            print("[STEP] 跳过 movej 到拍照点，直接从当前位置继续")
        else:
            print("[STEP] movej 到拍照点")
            robot.movej(PHOTO_JOINTS_RAD, acc=args.movej_acc, vel=args.movej_vel, wait=True)

        cam_side_tool = parse_vec3_csv(args.camera_side_tool)
        if args.pose_m_urx_rotvec_final.strip():
            tcp_pose = json.loads(args.pose_m_urx_rotvec_final)
            if not isinstance(tcp_pose, list) or len(tcp_pose) != 6:
                raise ValueError(f"--pose-m-urx-rotvec-final 必须是6个数: {tcp_pose}")
            print(f"[INFO] 使用命令行最终TCP位姿(original): {tcp_pose}")
            if args.disable_auto_wrist3_flip:
                print("[INFO] 已禁用自动手腕3翻转")
            else:
                tcp_pose, flipped, cam_side_z = enforce_camera_above_on_tcp_pose(tcp_pose, cam_side_tool)
                state = "下方(将翻转手腕3)" if cam_side_z < 0 else "上方(不翻转)"
                print(f"[INFO] 相机侧向量base.z={cam_side_z:.6f} -> {state}")
                if flipped:
                    print("[INFO] 已对最终TCP姿态绕工具Z轴旋转180度")
            print(f"[INFO] 使用命令行最终TCP位姿(used): {tcp_pose}")
        else:
            if args.grasp_pose_xyz_quat.strip():
                grasp_pose = json.loads(args.grasp_pose_xyz_quat)
                print(f"[INFO] 使用命令行抓取位姿: {grasp_pose}")
            else:
                run_capture(args.capture_bat)
                cap_dir, rgb_path, depth_path = latest_capture(Path(args.photo_dir))
                print(f"[INFO] 最新拍照目录: {cap_dir}")
                print(f"[INFO] rgb: {rgb_path}")
                print(f"[INFO] depth: {depth_path}")
                capture_tcp_pose = robot.getl()
                print(f"[INFO] 拍照时 TCP pose [x,y,z,rx,ry,rz]: {capture_tcp_pose}")

                print("[STEP] 检查 Ubuntu grasp 服务")
                if not wait_server_health(args.ubuntu_host, args.ubuntu_port, timeout_s=8.0):
                    raise RuntimeError(
                        f"无法连接 grasp 服务: http://{args.ubuntu_host}:{args.ubuntu_port}/health\n"
                        f"请先在 Ubuntu 启动: python3 /home/ubuntu/Desktop/zhenji/grasp_pose_server.py"
                    )

                print("[STEP] 上传图片到 Ubuntu 推理 grasp pose")
                infer_out = post_infer(
                    args.ubuntu_host,
                    args.ubuntu_port,
                    rgb_path,
                    depth_path,
                    capture_tcp_pose,
                )
                if not infer_out.get("ok", False):
                    raise RuntimeError(f"Ubuntu 推理失败: {infer_out}")
                if "grasp_pose_xyz_quat" not in infer_out:
                    raise RuntimeError(f"返回缺少 grasp_pose_xyz_quat: {infer_out}")
                grasp_pose = infer_out["grasp_pose_xyz_quat"]

            if args.disable_auto_wrist3_flip:
                grasp_pose_adj = grasp_pose
                print("[INFO] 已禁用自动手腕3翻转")
            else:
                grasp_pose_adj, flipped, cam_side_z = enforce_camera_above_by_wrist3_flip(grasp_pose, cam_side_tool)
                state = "下方(将翻转手腕3)" if cam_side_z < 0 else "上方(不翻转)"
                print(f"[INFO] 相机侧向量base.z={cam_side_z:.6f} -> {state}")
                if flipped:
                    print("[INFO] 已对抓取姿态绕工具Z轴旋转180度")

            tcp_pose = compute_tcp_pose_with_offset(
                grasp_pose_xyz_quat=grasp_pose_adj,
                tcp_offset_m=args.tcp_offset_m,
                offset_sign=args.offset_sign,
            )
            print(f"[INFO] grasp_pose_xyz_quat(original): {grasp_pose}")
            print(f"[INFO] grasp_pose_xyz_quat(used): {grasp_pose_adj}")
            print(f"[INFO] 偏移后 TCP pose [x,y,z,rx,ry,rz]: {tcp_pose}")

        robot.movel(tcp_pose, acc=args.movel_acc, vel=args.movel_vel, wait=True)

        if args.test_grasp_only:
            pause_for_user("\n抓取位姿测试完成。请手动处理夹爪后按 Enter 结束...")
            print("[DONE] 抓取位姿测试结束。")
            return

        pause_for_user("\n请手动闭合夹爪，完成后按 Enter 继续...")

        print("[STEP] movej 到放置点")
        robot.movej(PLACE_JOINTS_RAD, acc=args.movej_acc, vel=args.movej_vel, wait=True)

        pause_for_user("\n请手动打开夹爪，完成后按 Enter 继续...")

        print("[STEP] movej 回拍照点")
        robot.movej(PHOTO_JOINTS_RAD, acc=args.movej_acc, vel=args.movej_vel, wait=True)

        print("[DONE] 完整流程执行结束。")
    finally:
        try:
            robot.close()
        except Exception:
            pass


if __name__ == "__main__":
    main()
