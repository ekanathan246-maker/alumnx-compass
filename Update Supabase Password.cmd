@echo off
cd /d "%~dp0"
python -m app.update_password
if errorlevel 1 pause
