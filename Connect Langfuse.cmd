@echo off
cd /d "%~dp0"
python -m app.fuse_setup
if errorlevel 1 pause
