@echo off
setlocal
set "fj=%LOCALAPPDATA%\fjader\portable"
if not exist "%fj%\venv\Scripts\python.exe" (
  echo Install Fjaeder 1.3.1 first.
  pause
  exit /b 1
)
pushd "%fj%"
"venv\Scripts\python.exe" -X utf8 -m fjader.starttest
popd
pause
