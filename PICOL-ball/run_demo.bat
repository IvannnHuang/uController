@echo off
rem Gesture demo: 1-5 stroke, Space swing, Shift+Space strong, R ready, C calibrate.
rem H switches handedness. Use --live --train --port COM20 for guided motion recording.
cd /d "%~dp0"
".venv\Scripts\python.exe" -m desktop --demo %*
if errorlevel 1 pause
