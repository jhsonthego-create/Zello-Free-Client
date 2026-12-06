@echo off
setlocal
cd /d "%~dp0"
if "%~1"=="" (
 echo Usage: prepare-portable.cmd "C:\path\to\official-python-3.12.x-embed-amd64.zip"
 exit /b 1
)
if exist runtime (
 echo Runtime already exists. Refusing to overwrite it.
 exit /b 1
)
if not exist "%~1" exit /b 1
py -3.12 -c "import struct; assert struct.calcsize('P')==8"
if errorlevel 1 exit /b 1
py -3.12 -m zipfile -e "%~1" runtime
if errorlevel 1 goto fail
if not exist runtime\python.exe goto fail
if not exist runtime\python312._pth goto fail
runtime\python.exe -c "import sys,struct; assert sys.version_info[:2]==(3,12) and struct.calcsize('P')==8"
if errorlevel 1 goto fail
py -3.12 -m pip install --only-binary=:all: --target runtime\Lib\site-packages -r requirements.txt
if errorlevel 1 goto fail
>runtime\python312._pth echo python312.zip
>>runtime\python312._pth echo .
>>runtime\python312._pth echo Lib\site-packages
>>runtime\python312._pth echo ..
>>runtime\python312._pth echo import site
runtime\python.exe -c "import av,numpy,sounddevice,websockets; av.CodecContext.create('libopus','w'); print('Runtime import test passed')"
if errorlevel 1 goto fail
if not exist config.json copy config.example.json config.json >nul
echo Local runtime prepared. Run voice.cmd devices. Review redistribution guide before sharing binaries.
exit /b 0
:fail
echo Runtime preparation failed. Inspect errors. Remove only the incomplete runtime directory before retrying.
exit /b 1
