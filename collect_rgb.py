#!/usr/bin/env python3
"""
收集所有 rgb.png 文件并按顺序重命名的脚本
"""

import os
import shutil
import glob

# 源目录
SOURCE_DIR = "/home/ubuntu/Desktop/zhenji/photo"
# 目标目录
TARGET_DIR = "/home/ubuntu/Desktop/zhenji/rgb_collected"

# 创建目标目录
os.makedirs(TARGET_DIR, exist_ok=True)

# 查找所有 rgb.png 文件
rgb_files = glob.glob(os.path.join(SOURCE_DIR, "**", "rgb.png"), recursive=True)

print(f"找到 {len(rgb_files)} 个 rgb.png 文件")

# 按顺序复制并重命名文件
for i, src_path in enumerate(rgb_files, 1):
    # 构建目标文件名
    dest_filename = f"{i}.png"
    dest_path = os.path.join(TARGET_DIR, dest_filename)
    
    # 复制文件
    shutil.copy2(src_path, dest_path)
    print(f"复制 {src_path} -> {dest_path}")

print(f"\n所有文件已成功复制到 {TARGET_DIR}")
print(f"总共处理了 {len(rgb_files)} 个文件")