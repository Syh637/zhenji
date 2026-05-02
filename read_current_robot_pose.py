#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import json
import math
import sys
import time
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="读取UR机械臂当前位姿和关节角")
    parser.add_argument("--robot-ip", default="192.168.1.103", help="UR机械臂IP")
    parser.add_argument("--connect-sleep", type=float, default=0.3, help="连接后等待秒数")
    parser.add_argument("--realtime", action="store_true", help="启用实时监控接口")
    parser.add_argument("--firmware", type=float, default=None, help="实时模式下UR固件版本，如 5.1")
    parser.add_argument("--json", action="store_true", help="以JSON格式输出")
    return parser.parse_args()


def format_list(values, digits: int) -> str:
    return "[" + ", ".join(f"{v:.{digits}f}" for v in values) + "]"


def main() -> None:
    args = parse_args()

    urx_repo = Path(__file__).resolve().parent / "python-urx"
    if str(urx_repo) not in sys.path:
        sys.path.insert(0, str(urx_repo))

    import urx  # noqa: E402

    connect_kwargs = {}
    if args.realtime:
        connect_kwargs["use_rt"] = True
        if args.firmware is not None:
            connect_kwargs["urFirm"] = args.firmware

    robot = urx.Robot(args.robot_ip, **connect_kwargs)
    try:
        if args.connect_sleep > 0:
            time.sleep(args.connect_sleep)

        tcp_pose = robot.getl()  # [x, y, z, rx, ry, rz], 单位(m, rad)
        joints_rad = robot.getj()
        joints_deg = [math.degrees(v) for v in joints_rad]

        if args.json:
            print(
                json.dumps(
                    {
                        "robot_ip": args.robot_ip,
                        "tcp_pose_m_rad": tcp_pose,
                        "joint_rad": joints_rad,
                        "joint_deg": joints_deg,
                    },
                    ensure_ascii=False,
                )
            )
            return

        print(f"Robot IP: {args.robot_ip}")
        print("TCP Pose [x, y, z, rx, ry, rz] (m, rad):")
        print(format_list(tcp_pose, 6))
        print("Joint Angles (rad):")
        print(format_list(joints_rad, 6))
        print("Joint Angles (deg):")
        print(format_list(joints_deg, 3))
    finally:
        robot.close()


if __name__ == "__main__":
    main()
