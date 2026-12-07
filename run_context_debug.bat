@echo off
setlocal
cd /d "%~dp0"

set "PY=%USERPROFILE%\ContextBrowser\venv\Scripts\python.exe"
if not exist "%PY%" (
    echo.
    echo   Context is not set up yet.
    echo   Run run_context.bat once, then try this again.
    echo.
    pause
    exit /b 1
)

echo   Starting Context with a console window so errors stay visible...
echo.
"%PY%" -m context_browser
set "CODE=%ERRORLEVEL%"
echo.
echo   Context exited with code %CODE%.
pause
exit /b %CODE%
