@echo off
setlocal
cd /d "%~dp0"
if exist ".venv-rsdb\Scripts\python.exe" (
    ".venv-rsdb\Scripts\python.exe" -I -B offline.py --tests
) else (
    py -3 -I -B -c "import sys" >nul 2>&1
    if errorlevel 1 (
        python -I -B offline.py --tests
    ) else (
        py -3 -I -B offline.py --tests
    )
)
set "result=%errorlevel%"
echo.
if not "%result%"=="0" echo Tests or setup failed. See the output above.
pause
exit /b %result%
