@echo off
setlocal

pushd "%~dp0" >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Failed to enter script directory: %~dp0
  exit /b 1
)

set SCRIPT=%CD%\gripper_modbus_monitor.py
set IP=192.168.2.10
set PORT=502
set UNIT_ID=1
set INTERVAL_MS=200

if not exist "%SCRIPT%" (
  echo [ERROR] Script not found: %SCRIPT%
  popd
  exit /b 1
)

echo [INFO] Wide monitor: %IP%:%PORT% unit=%UNIT_ID%
echo [INFO] Watching FC1/FC2 from addr 0 with larger ranges (FC3/FC4 disabled).

echo [INFO] This is heavier polling; press Ctrl+C to stop.

where py >nul 2>nul
if not errorlevel 1 (
  py -3.9 "%SCRIPT%" --ip %IP% --port %PORT% --unit-id %UNIT_ID% --interval-ms %INTERVAL_MS% --coils-start 0 --coils-count 512 --discrete-start 0 --discrete-count 512 --no-fc3 --no-fc4
  set RET=%errorlevel%
  popd
  exit /b %RET%
)

python "%SCRIPT%" --ip %IP% --port %PORT% --unit-id %UNIT_ID% --interval-ms %INTERVAL_MS% --coils-start 0 --coils-count 512 --discrete-start 0 --discrete-count 512 --no-fc3 --no-fc4
set RET=%errorlevel%
popd
exit /b %RET%
