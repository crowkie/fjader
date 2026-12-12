@echo off
setlocal
cd /d "%~dp0"
py -3.13 -X utf8 setup_portable.py --remove
pause
