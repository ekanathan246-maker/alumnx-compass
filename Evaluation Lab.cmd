@echo off
setlocal
set "COMPASS_OPEN_EVALUATION=1"
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m app.desktop
) else (
  if exist "..\..\work\deps" (
    set "PYTHONPATH=%CD%\..\..\work\deps;%CD%\..\..\work\embed;%CD%\..\..\work\deps\win32;%CD%\..\..\work\deps\win32\lib;%CD%\..\..\work\deps\pythonwin"
    set "PATH=%CD%\..\..\work\deps\pywin32_system32;%PATH%"
    set "FASTEMBED_CACHE_PATH=%CD%\..\..\work\models"
    set "HF_HOME=%CD%\..\..\work\hf"
    set "HF_HUB_OFFLINE=1"
  )
  python -m app.desktop
)
if errorlevel 1 pause
