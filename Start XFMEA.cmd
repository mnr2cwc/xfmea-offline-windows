@echo off
setlocal
cd /d "%~dp0"
py -3.12 -c "import sys" >nul 2>&1
if errorlevel 1 (
    python -I offline.py
) else (
    py -3.12 -I offline.py
)
if errorlevel 1 (
    echo.
    echo Setup or startup failed. Check the message above and see README.md.
    echo This offline package needs 64-bit Python 3.12 and ReliaSoft 2023.
    pause
    exit /b 1
)
