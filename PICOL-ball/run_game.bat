@echo off
rem PICOL-ball with the real paddle (Pico found automatically). Extra args pass through, e.g. --port COM4
cd /d "%~dp0"
".venv\Scripts\python.exe" -m desktop --recorded-database %*
if errorlevel 1 pause
