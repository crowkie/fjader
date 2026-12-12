@echo off
setlocal
cd /d "%~dp0"
py -3.13 -X utf8 setup_portable.py
if errorlevel 1 (
    echo Setup failed. Check the messages above and read README.md.
    pause
    exit /b 1
)
pause
