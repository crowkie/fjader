@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "runtime=%LOCALAPPDATA%\fjader\runtime-x64"
if exist "%runtime%\fjader-owned" goto managed
py --list 2>nul | findstr /L /C:"3.13" >nul
if errorlevel 1 goto managed
py -3.13 -c "import struct,sys;sys.exit(struct.calcsize('P')!=8)" >nul 2>&1
if errorlevel 1 goto managed
py -3.13 -X utf8 setup_portable.py
if errorlevel 1 goto failed
goto done

:managed
echo Setting up private Python 3.13 for Fjaeder / Installerar privat Python 3.13
if exist "%runtime%" if not exist "%runtime%\fjader-owned" goto failed
if not exist "%runtime%" mkdir "%runtime%"
if not exist "%runtime%" goto failed
type nul > "%runtime%\fjader-owned" || goto failed
set "UV_PYTHON_INSTALL_DIR=%runtime%\python"
set "UV_NO_CONFIG=1"
set "UV_MANAGED_PYTHON=1"
set "FJADER_UV=%runtime%\uv.exe"
powershell.exe -NoProfile -NonInteractive -Command ^
 "$ErrorActionPreference='Stop'; $hash='acd56d3aa1f34368c52f7f5d3230abdf3e17f43247c396c0096821f5219b5c6c'; $zip=Join-Path $env:runtime 'uv.zip';" ^
 "if (!(Test-Path -LiteralPath $zip) -or (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $hash) { $ProgressPreference='SilentlyContinue'; Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-pc-windows-msvc.zip' -OutFile $zip };" ^
 "if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $hash) { throw 'uv checksum mismatch' };" ^
 "Expand-Archive -LiteralPath $zip -DestinationPath $env:runtime -Force; & $env:FJADER_UV python install --no-bin --no-registry 3.13; if ($LASTEXITCODE) {exit 1};" ^
 "$exe = & $env:FJADER_UV python find --managed-python 3.13; if ($LASTEXITCODE) {exit 1}; & $exe -X utf8 setup_portable.py --uv; exit $LASTEXITCODE"
if errorlevel 1 goto failed
:done
pause
exit /b 0

:failed
echo Setup failed / Installationen misslyckades. See README.md or README.sv.md.
pause
exit /b 1
