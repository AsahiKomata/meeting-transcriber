@echo off
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
set "VENV=%~dp0.venv"
if "%~1"=="" (
  echo Drag and drop a recording onto this file.
  goto end
)
if exist "%VENV%\ready.txt" goto run

set "PY="
for %%v in (3.12 3.11 3.13 3.10) do (
  if not defined PY py -%%v -c "import sys" >nul 2>&1 && set "PY=py -%%v"
)
if not defined PY (
  echo Python 3.10 - 3.13 was not found.
  goto end
)
%PY% -m venv "%VENV%" || goto fail
"%VENV%\Scripts\python.exe" -m pip install -r "%~dp0requirements.txt" || goto fail
echo ok> "%VENV%\ready.txt"

:run
"%VENV%\Scripts\python.exe" "%~dp0transcribe.py" %* || goto fail
goto end

:fail
echo.
echo FAILED. See the messages above.
:end
pause
