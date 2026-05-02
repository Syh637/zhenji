#!/bin/bash
 
# 定义库路径
CAMSDK_PATH="/home/ubuntu/Desktop/zhenji/CamSDK/CamSDK_CPP"
LIBRARY_PATH="${CAMSDK_PATH}/lib/linux_x86_64"
OPENCV_PATH="${LIBRARY_PATH}/3rdparty/opencv"
 
# 设置库路径
export LD_LIBRARY_PATH="${LIBRARY_PATH}:${OPENCV_PATH}:${LD_LIBRARY_PATH}"
 
# 运行程序
./camera_capture