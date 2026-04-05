@echo off
cd /d "%~dp0"
echo Starting Open WebUI...
echo.
echo If this is the first run, it may take a moment to initialize.
echo Access the UI at: http://localhost:8080
echo.
call .ui_venv\Scripts\activate
open-webui serve
pause
