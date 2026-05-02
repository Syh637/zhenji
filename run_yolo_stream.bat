@echo off
setlocal enabledelayedexpansion

REM ===== Config =====
set MODEL_PATH=runs\detect\runs\detect\train_zhenji\weights\best.pt
set CAM_IP=192.168.2.11
set CONF=0.5
set DEVICE=

REM ===== Script root =====
set ROOT=%~dp0

REM ===== SDK runtime paths =====
set PATH=%ROOT%CamSDK\CamSDK_CPP\bin;%ROOT%CamSDK\CamSDK_CPP\bin\3rdparty\opencv;%ROOT%CamSDK\CamSDK_CPP\bin\libtiff;%ROOT%CamSDK\CamSDK_Python\samples;%ROOT%CamSDK\CamSDK_Python\samples\PyCameraSDK;%PATH%

echo [INFO] Model path: %MODEL_PATH%
echo [INFO] Camera IP: %CAM_IP%

where py >nul 2>nul
if not errorlevel 1 (
  echo [INFO] Try: py -3.9
  py -3.9 "%ROOT%run_yolo_stream.py" --model "%MODEL_PATH%" --ip %CAM_IP% --conf %CONF% --device "%DEVICE%"
  if not errorlevel 1 goto success

  echo [INFO] Try: py -3.8
  py -3.8 "%ROOT%run_yolo_stream.py" --model "%MODEL_PATH%" --ip %CAM_IP% --conf %CONF% --device "%DEVICE%"
  if not errorlevel 1 goto success
)

echo [INFO] Try: python
python "%ROOT%run_yolo_stream.py" --model "%MODEL_PATH%" --ip %CAM_IP% --conf %CONF% --device "%DEVICE%"
if not errorlevel 1 goto success

echo [ERROR] YOLO stream failed. Check Python version, dependencies, and camera network.
exit /b 1

:success
echo [OK] YOLO stream started.
exit /b 0
