#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import math
import sys
import time
from pathlib import Path


PHOTO_JOINTS_DEG = [167.470, -116.301, 110.531, -84.470, -88.963, 9.111]
GRASP_JOINTS_DEG = [142.608, -97.737, 147.861, -134.534, -95.824, 22.640]
LIFT_JOINTS_DEG = [142.652, -117.502, 125.246, -92.176, -95.780, 22.455]
PLACE_JOINTS_DEG = [118.546, -85.946, 102.881, -112.219, -98.089, -112.301]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="按固定点位依次运行 UR 机械臂")
    parser.add_argument("--robot-ip", default="192.168.1.103", help="UR机械臂IP")
    parser.add_argument("--acc", type=float, default=0.8, help="movej 加速度")
    parser.add_argument("--vel", type=float, default=0.4, help="movej 速度")
    parser.add_argument("--connect-sleep", type=float, default=0.3, help="连接后等待秒数")
    parser.add_argument("--no-pause", action="store_true", help="禁用暂停等待回车")
    return parser.parse_args()


def format_list(values, digits: int) -> str:
    return "[" + ", ".join(f"{v:.{digits}f}" for v in values) + "]"


def deg_to_rad(values_deg: list[float]) -> list[float]:
    return [math.radians(v) for v in values_deg]


def print_current_pose(robot) -> None:
    tcp_pose = robot.getl()
    joints_rad = robot.getj()
    joints_deg = [math.degrees(v) for v in joints_rad]
    print("TCP Pose [x, y, z, rx, ry, rz] (m, rad):")
    print(format_list(tcp_pose, 6))
    print("Joint Angles (rad):")
    print(format_list(joints_rad, 6))
    print("Joint Angles (deg):")
    print(format_list(joints_deg, 3))


def wait_enter_if_needed(enabled: bool, msg: str = "暂停，按Enter继续...") -> None:
    if enabled:
        input(msg)


def move_and_report(robot, name: str, joints_deg: list[float], acc: float, vel: float) -> None:
    joints_rad = deg_to_rad(joints_deg)
    print(f"\n{name}")
    print(f"目标关节角(deg): {format_list(joints_deg, 3)}")
    print(f"目标关节角(rad): {format_list(joints_rad, 6)}")
    robot.movej(joints_rad, acc=acc, vel=vel, wait=True)
    print_current_pose(robot)


def main() -> None:
    args = parse_args()

    urx_repo = Path(__file__).resolve().parent / "python-urx"
    if str(urx_repo) not in sys.path:
        sys.path.insert(0, str(urx_repo))

    import urx  # noqa: E402

    robot = urx.Robot(args.robot_ip)
    try:
        if args.connect_sleep > 0:
            time.sleep(args.connect_sleep)

        print(f"Robot IP: {args.robot_ip}")
        print(f"movej 参数: acc={args.acc}, vel={args.vel}")

        move_and_report(robot, "拍照点", PHOTO_JOINTS_DEG, args.acc, args.vel)
        wait_enter_if_needed(not args.no_pause)

        move_and_report(robot, "抓取点", GRASP_JOINTS_DEG, args.acc, args.vel)
        wait_enter_if_needed(not args.no_pause)

        move_and_report(robot, "抬升点", LIFT_JOINTS_DEG, args.acc, args.vel)

        move_and_report(robot, "放置点", PLACE_JOINTS_DEG, args.acc, args.vel)
        wait_enter_if_needed(not args.no_pause)

        print("\n回到拍照点")
        move_and_report(robot, "拍照点", PHOTO_JOINTS_DEG, args.acc, args.vel)
    finally:
        robot.close()


if __name__ == "__main__":
    main()
