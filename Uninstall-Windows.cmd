@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "runtime=%LOCALAPPDATA%\fjader\runtime-x64"
if exist "%runtime%\fjader-owned" goto managed
py -3.13 -X utf8 setup_portable.py --remove
if errorlevel 1 goto failed
goto done

:managed
set "UV_PYTHON_INSTALL_DIR=%runtime%\python"
set "UV_NO_CONFIG=1"
powershell.exe -NoProfile -NonInteractive -Command ^
 "$ErrorActionPreference='Stop'; $uv=Join-Path $env:runtime 'uv.exe'; $exe = & $uv python find --managed-python --no-python-downloads 3.13; if ($LASTEXITCODE) {exit 1}; & $exe -X utf8 setup_portable.py --remove; exit $LASTEXITCODE"
if errorlevel 1 goto failed
rmdir /s /q "%runtime%"
if exist "%runtime%" goto failed
:done
pause
exit /b 0
:failed
echo Uninstall failed / Avinstallationen misslyckades.
pause
exit /b 1
