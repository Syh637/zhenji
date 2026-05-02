@echo off
setlocal

set ROOT=%~dp0
set SCRIPT=%ROOT%gripper_io_control.py

set IP=192.168.2.10
set PORT=502
set RM_IO_OPEN=1
set RM_IO_CLOSE=3

if not exist "%SCRIPT%" (
  echo [ERROR] Script not found: %SCRIPT%
  exit /b 1
)

where py >nul 2>nul
if not errorlevel 1 (
  py -3.9 "%SCRIPT%" --ip %IP% --port %PORT% --action rm_close --rm-io-open %RM_IO_OPEN% --rm-io-close %RM_IO_CLOSE%
  exit /b %errorlevel%
)

python "%SCRIPT%" --ip %IP% --port %PORT% --action rm_close --rm-io-open %RM_IO_OPEN% --rm-io-close %RM_IO_CLOSE%
exit /b %errorlevel%
