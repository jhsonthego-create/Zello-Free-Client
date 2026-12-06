@echo off
setlocal
cd /d "%~dp0"
if not exist config.json copy config.example.json config.json >nul
if not exist .venv\Scripts\python.exe (
  py -3.12 -m venv .venv
  if errorlevel 1 goto fail
)
.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip check
if errorlevel 1 goto fail
.venv\Scripts\python.exe -c "import av,numpy,sounddevice,websockets; av.CodecContext.create('libopus','w'); print('Dependencies and Opus encoder available')"
if errorlevel 1 goto fail
echo Installed. Run voice.cmd devices.
exit /b 0
:fail
echo Installation failed. Check that official 64-bit Python 3.12 and its py launcher are installed.
exit /b 1
