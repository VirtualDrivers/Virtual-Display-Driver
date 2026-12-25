@echo off
setlocal
cd /d "%~dp0"
if not exist ".build-env\Scripts\python.exe" (
  python -m venv .build-env || goto :fail
)
set "PY=.build-env\Scripts\python.exe"
"%PY%" -m pip install --disable-pip-version-check "pyinstaller==6.16.0" || goto :fail
"%PY%" -m PyInstaller --noconfirm --clean --onefile --console --hide-console hide-early --name MaplePointer app.py || goto :fail
dist\MaplePointer.exe --self-test || goto :fail
dist\MaplePointer.exe --ui-test || goto :fail
"%PY%" tests\packaged_mcp.py dist\MaplePointer.exe || goto :fail
echo Built and tested: dist\MaplePointer.exe
exit /b 0
:fail
echo Build failed. Use 64-bit CPython 3.12 with tkinter.
if not defined CI pause
exit /b 1
