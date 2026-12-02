@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m game %*
) else (
    python -m game %*
)
if errorlevel 1 pause
