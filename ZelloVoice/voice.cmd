@echo off
setlocal
if exist "%~dp0runtime\python.exe" (
  "%~dp0runtime\python.exe" "%~dp0voice.py" %*
  exit /b
)
if not exist "%~dp0.venv\Scripts\python.exe" (
  echo Run install.cmd first.
  exit /b 1
)
"%~dp0.venv\Scripts\python.exe" "%~dp0voice.py" %*
exit /b %errorlevel%
