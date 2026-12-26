@echo off
setlocal
cd /d "%~dp0"
if exist ".venv-rsdb\Scripts\python.exe" (
    ".venv-rsdb\Scripts\python.exe" -I -B offline.py
) else (
    py -3 -I -B -c "import sys" >nul 2>&1
    if errorlevel 1 (
        python -I -B offline.py
    ) else (
        py -3 -I -B offline.py
    )
)
if errorlevel 1 (
    echo.
    echo Setup or startup failed. Check the message above and see README.md.
    pause
    exit /b 1
)
