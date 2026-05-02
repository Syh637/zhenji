#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import datetime
import json
import os
import sys

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
PY_SAMPLES = os.path.join(ROOT, "CamSDK", "CamSDK_Python", "samples")
PY_SDK = os.path.join(PY_SAMPLES, "PyCameraSDK")

for p in [PY_SDK, PY_SAMPLES]:
    if p not in sys.path:
        sys.path.insert(0, p)

from GenericError import AC_OK, AC_E_NOT_EXIST  # noqa: E402
from Common import FrameData  # noqa: E402
from Camera import Camera  # noqa: E402


def discover_and_open(cam, wanted_ip):
    ret, cam_info_list = cam.DiscoverCameras()
    print(f"DiscoverCameras ret={ret}, count={len(cam_info_list)}")
    for i, info in enumerate(cam_info_list):
        print(f"[{i}] ip={info.cameraIP}, status={info.errorCode}, sn={info.serialNum}")

    if ret != AC_OK or not cam_info_list:
        raise RuntimeError(f"未发现相机，ret={ret}")

    selected = None
    for info in cam_info_list:
        if wanted_ip and info.cameraIP != wanted_ip:
            continue
        open_ret = cam.Open(info)
        if open_ret == AC_OK:
            selected = info
            print(f"Open camera OK: {info.cameraIP}")
            break

    if selected is None:
        raise RuntimeError(f"打开相机失败（目标IP={wanted_ip}）")

    return selected


def configure_outputs(cam_info):
    out = cam_info.outputSettings
    out.sendPoint3D = False
    out.sendPointUV = False
    out.sendTriangleIndices = False
    out.sendDepthmap = True
    out.sendNormals = False
    out.sendPointColor = False
    out.sendTexture = (cam_info.rgbStatus != AC_E_NOT_EXIST)
    out.sendRemapTexture = False


def save_outputs(frame_data, cam_info, out_dir):
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    cap_dir = os.path.join(out_dir, ts)
    os.makedirs(cap_dir, exist_ok=True)

    saved = []

    if frame_data.depthmapSize > 0:
        if cam_info.camParam.depthType == 1:
            h, w = cam_info.camParam.textureHeight, cam_info.camParam.textureWidth
        else:
            h, w = cam_info.camParam.irHeight, cam_info.camParam.irWidth

        depth = np.array(frame_data.depthmap, dtype=np.float32).reshape(h, w)

        npy_path = os.path.join(cap_dir, "depth.npy")
        np.save(npy_path, depth)
        saved.append(npy_path)

        valid = depth[depth > 0]
        vis = np.zeros((h, w), dtype=np.uint8)
        if valid.size > 0:
            dmin, dmax = float(valid.min()), float(valid.max())
            if dmax > dmin:
                vis = np.clip((depth - dmin) / (dmax - dmin) * 255.0, 0, 255).astype(np.uint8)
        vis_col = cv2.applyColorMap(vis, cv2.COLORMAP_JET)
        vis_path = os.path.join(cap_dir, "depth_vis.png")
        cv2.imwrite(vis_path, vis_col)
        saved.append(vis_path)

    if frame_data.textureSize > 0:
        h = cam_info.camParam.textureHeight
        w = cam_info.camParam.textureWidth
        rgb = np.array(frame_data.texture, dtype=np.uint8).reshape(h, w, 3)
        rgb_path = os.path.join(cap_dir, "rgb.png")
        cv2.imwrite(rgb_path, rgb)
        saved.append(rgb_path)



    meta = {
        "camera_ip": cam_info.cameraIP,
        "serial": cam_info.serialNum,
        "timestamp": ts,
        "ir_width": int(cam_info.camParam.irWidth),
        "ir_height": int(cam_info.camParam.irHeight),
        "texture_width": int(cam_info.camParam.textureWidth),
        "texture_height": int(cam_info.camParam.textureHeight),
        "depth_size": int(frame_data.depthmapSize),
        "texture_size": int(frame_data.textureSize),
    }
    meta_path = os.path.join(cap_dir, "meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    saved.append(meta_path)

    return cap_dir, saved


def main():
    parser = argparse.ArgumentParser(description="Capture one frame from camera and save to output directory")
    parser.add_argument("--ip", default="192.168.2.11", help="Camera IP")
    parser.add_argument("--out", default=r"\\tsclient\home\ubuntu\Desktop\zhenji\photo", help="Output folder")
    args = parser.parse_args()

    out_root = os.path.abspath(args.out)
    os.makedirs(out_root, exist_ok=True)

    cam = Camera().CreateCamera()
    cam_info = None

    try:
        cam_info = discover_and_open(cam, args.ip)
        configure_outputs(cam_info)

        frame_data = FrameData()
        ret = cam.Capture(cam_info, frame_data)
        if ret != AC_OK:
            raise RuntimeError(f"Capture失败, ret={ret}")

        cap_dir, files = save_outputs(frame_data, cam_info, out_root)
        print("Capture success")
        print(f"Saved dir: {cap_dir}")
        for f in files:
            print(f"  - {f}")

    finally:
        if cam_info is not None:
            try:
                cam.Close(cam_info)
            except Exception:
                pass


if __name__ == "__main__":
    main()