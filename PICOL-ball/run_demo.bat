@echo off
rem PICOL-ball with mouse and keyboard (no hardware)
cd /d "%~dp0"
".venv\Scripts\python.exe" -m desktop --demo %*
if errorlevel 1 pause
