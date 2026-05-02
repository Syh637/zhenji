@echo off
setlocal

set SCRIPT_NAME=gripper_modbus_monitor.py

pushd "%~dp0" >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Failed to enter script directory: %~dp0
  exit /b 1
)

set ROOT=%CD%
set SCRIPT=%ROOT%\%SCRIPT_NAME%

set IP=192.168.2.10
set PORT=502
set UNIT_ID=1
set INTERVAL_MS=100

if not exist "%SCRIPT%" (
  echo [ERROR] Script not found: %SCRIPT%
  popd
  exit /b 1
)

echo [INFO] Monitoring %IP%:%PORT% unit=%UNIT_ID%
echo [INFO] Toggle gripper in vendor software; watch changed addresses below.

where py >nul 2>nul
if not errorlevel 1 (
  py -3.9 "%SCRIPT%" --ip %IP% --port %PORT% --unit-id %UNIT_ID% --interval-ms %INTERVAL_MS%
  set RET=%errorlevel%
  popd
  exit /b %RET%
)

python "%SCRIPT%" --ip %IP% --port %PORT% --unit-id %UNIT_ID% --interval-ms %INTERVAL_MS%
set RET=%errorlevel%
popd
exit /b %RET%
