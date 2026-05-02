#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import sys
import time
from pathlib import Path


PHOTO_JOINTS_RAD = [2.922901, -2.029841, 1.929136, -1.474284, -1.552700, 0.159016]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Move UR robot to photo point by joint angles.")
    parser.add_argument("--robot-ip", default="192.168.1.103", help="UR robot IP")
    parser.add_argument("--acc", type=float, default=0.2, help="movej acceleration")
    parser.add_argument("--vel", type=float, default=0.1, help="movej velocity")
    parser.add_argument("--connect-sleep", type=float, default=0.3, help="seconds to wait after connect")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    repo_root = Path(__file__).resolve().parent / "python-urx"
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    import urx  # noqa: E402

    robot = urx.Robot(args.robot_ip)
    try:
        if args.connect_sleep > 0:
            time.sleep(args.connect_sleep)

        print(f"[INFO] Robot IP: {args.robot_ip}")
        print(f"[INFO] Target joints(rad): {PHOTO_JOINTS_RAD}")
        print(f"[INFO] movej acc={args.acc}, vel={args.vel}")
        robot.movej(PHOTO_JOINTS_RAD, acc=args.acc, vel=args.vel, wait=True)
        print("[DONE] Reached photo point.")
    finally:
        robot.close()


if __name__ == "__main__":
    main()