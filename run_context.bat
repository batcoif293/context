@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "VENV=%USERPROFILE%\ContextBrowser\venv"
set "PY=%VENV%\Scripts\python.exe"
set "PYW=%VENV%\Scripts\pythonw.exe"

set "PYTHON=python"
where python >nul 2>nul
if errorlevel 1 (
    where py >nul 2>nul
    if not errorlevel 1 set "PYTHON=py -3"
)

%PYTHON% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if errorlevel 1 (
    echo.
    echo   Context needs Python 3.10 or newer.
    echo   Install it from https://www.python.org/downloads/
    echo   and tick "Add python.exe to PATH" during setup.
    echo.
    echo   No administrator rights are required.
    pause
    exit /b 1
)

if not exist "%PY%" (
    echo.
    echo   Setting up Context for the first time...
    echo   Creating a private Python environment in:
    echo   %VENV%
    echo.
    %PYTHON% -m venv "%VENV%"
    if errorlevel 1 goto :failed
)

"%PY%" -c "import PySide6" >nul 2>nul
if errorlevel 1 (
    echo.
    echo   Installing PySide6 for Context. This is a one-time download.
    echo   It installs into your user profile, not Program Files.
    echo.
    "%PY%" -m pip install --disable-pip-version-check --no-input -r "%~dp0requirements.txt"
    if errorlevel 1 goto :failed
)

start "" "%PYW%" -m context_browser
exit /b 0

:failed
echo.
echo   Context could not finish setting up.
echo   Run run_context_debug.bat to see the full error output.
echo.
pause
exit /b 1
