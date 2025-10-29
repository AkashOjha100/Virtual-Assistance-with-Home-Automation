@echo off
setlocal
set PORT=COM7

echo Closing processes using %PORT%...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr %PORT%') do (
    taskkill /F /PID %%a
)

echo Resetting port permissions...
reg add "HKEY_LOCAL_MACHINE\HARDWARE\DEVICEMAP\SERIALCOMM" /v %PORT% /t REG_SZ /d %PORT% /f
reg add "HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Control\COM Name Arbiter" /v ComDB /t REG_BINARY /d "" /f

echo Please reconnect your Arduino
pause