@echo off
setlocal

pushd "%~dp0" >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Failed to enter script directory: %~dp0
  exit /b 1
)

set WORK=%TEMP%\gripper_pci_monitor_run
if exist "%WORK%" rd /s /q "%WORK%"
mkdir "%WORK%"
if errorlevel 1 (
  echo [ERROR] Failed to create work dir: %WORK%
  popd
  exit /b 1
)

copy /y "gripper_pci_monitor.py" "%WORK%\" >nul
copy /y "gripper_pci464e_control.py" "%WORK%\" >nul
copy /y "zauxdll64.dll" "%WORK%\" >nul
copy /y "zauxdll.dll" "%WORK%\" >nul
copy /y "zmotion.dll" "%WORK%\" >nul

if exist "D:\ForwardFlow1.2.7" (
  xcopy /y /q "D:\ForwardFlow1.2.7\*.dll" "%WORK%\" >nul
)

set CARD_INDEX=0
set INTERVAL_MS=100
set START_CH=0
set COUNT=16
set PY64=%LocalAppData%\Programs\Python\Python39\python.exe

echo [INFO] PCI/local monitor card=%CARD_INDEX%, ch=%START_CH%..%COUNT%
echo [INFO] Local work dir: %WORK%

pushd "%WORK%" >nul
if exist "%PY64%" (
  "%PY64%" "gripper_pci_monitor.py" --dll-dir . --card-index %CARD_INDEX% --interval-ms %INTERVAL_MS% --start %START_CH% --count %COUNT%
  set RET=%errorlevel%
  popd
  popd
  exit /b %RET%
)

py -3.9-64 "gripper_pci_monitor.py" --dll-dir . --card-index %CARD_INDEX% --interval-ms %INTERVAL_MS% --start %START_CH% --count %COUNT%
set RET=%errorlevel%
popd
popd
exit /b %RET%
