@echo off
setlocal enabledelayedexpansion

REM ===== Config =====
set CAM_IP=192.168.2.11
set OUT_DIR=%~dp0photo

REM ===== Script root =====
set ROOT=%~dp0

REM ===== SDK runtime paths =====
set PATH=%ROOT%CamSDK\CamSDK_CPP\bin;%ROOT%CamSDK\CamSDK_CPP\bin\3rdparty\opencv;%ROOT%CamSDK\CamSDK_CPP\bin\libtiff;%ROOT%CamSDK\CamSDK_Python\samples;%ROOT%CamSDK\CamSDK_Python\samples\PyCameraSDK;%PATH%

echo [INFO] Camera IP: %CAM_IP%
echo [INFO] Output dir: %OUT_DIR%

where py >nul 2>nul
if not errorlevel 1 (
  echo [INFO] Try: py -3.9
  py -3.9 "%ROOT%capture_windows.py" --ip %CAM_IP% --out "%OUT_DIR%"
  if not errorlevel 1 goto success

  echo [INFO] Try: py -3.8
  py -3.8 "%ROOT%capture_windows.py" --ip %CAM_IP% --out "%OUT_DIR%"
  if not errorlevel 1 goto success
)

echo [INFO] Try: python
python "%ROOT%capture_windows.py" --ip %CAM_IP% --out "%OUT_DIR%"
if not errorlevel 1 goto success

echo [ERROR] Capture failed. Check Python version, dependencies, and camera network.
exit /b 1

:success
echo [OK] Capture completed.
exit /b 0
