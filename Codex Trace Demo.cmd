@echo off
cd /d "%~dp0"
python -m app.codex_demo
if errorlevel 1 pause
