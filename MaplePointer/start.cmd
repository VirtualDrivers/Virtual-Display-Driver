@echo off
setlocal
cd /d "%~dp0"
where py.exe >nul 2>&1
if errorlevel 1 (
  python app.py %*
) else (
  py -3 app.py %*
)
if errorlevel 1 (
  echo Install Python 3.8+ with Tcl/Tk from python.org or use the Actions executable.
  pause
  exit /b 1
)
