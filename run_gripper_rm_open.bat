@echo off
setlocal

REM PCI464E gripper open script (no RM extension control)
REM Default mode is local PCI card control.

set ROOT=%~dp0
set SCRIPT=gripper_pci464e_control.py

REM ===== Config =====
set MODE=pci
set CARD_INDEX=0
set CARD_IP=192.168.0.218
set IO_OPEN=1
set IO_CLOSE=3
set PULSE_MS=80
set RELEASE_AFTER_PULSE=0

echo [INFO] Mode=%MODE%, open=IO%IO_OPEN%, close=IO%IO_CLOSE%
if /I "%MODE%"=="pci" (
  echo [INFO] Using local PCI card index=%CARD_INDEX%
) else (
  echo [INFO] Using ETH card ip=%CARD_IP%
)

pushd "%ROOT%" >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Failed to map project directory: %ROOT%
  exit /b 1
)
set DLL_DIR=%CD%
if "%DLL_DIR:~-1%"=="\" set DLL_DIR=%DLL_DIR:~0,-1%

if not exist "%SCRIPT%" (
  echo [ERROR] Script not found: %SCRIPT%
  exit /b 1
)

if not exist "%ROOT%zauxdll64.dll" (
  if not exist "%ROOT%zauxdll.dll" (
    echo [ERROR] zauxdll not found in: %ROOT%
    echo [ERROR] Place zauxdll64.dll or zauxdll.dll beside this bat.
    exit /b 1
  )
)

set EXTRA=
if "%RELEASE_AFTER_PULSE%"=="1" set EXTRA=--release-after-pulse

set CMD_ARGS=--mode %MODE% --card-index %CARD_INDEX% --ip %CARD_IP% --action open --io-open %IO_OPEN% --io-close %IO_CLOSE% --pulse-ms %PULSE_MS% --one-based-io %EXTRA%

where py >nul 2>nul
if not errorlevel 1 (
  py -3.9 "%SCRIPT%" --dll-dir "%DLL_DIR%" %CMD_ARGS%
  if not errorlevel 1 goto success
)

python "%SCRIPT%" --dll-dir "%DLL_DIR%" %CMD_ARGS%
if not errorlevel 1 goto success

echo [ERROR] PCI464E gripper open command failed.
popd
exit /b 1

:success
echo [OK] PCI464E gripper open command sent.
popd
exit /b 0
