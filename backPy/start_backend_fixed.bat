@echo off
setlocal EnableExtensions EnableDelayedExpansion

cd /d "%~dp0"

echo [1/4] Checking Python...
where py >nul 2>nul
if %errorlevel%==0 (
    set "PYTHON_CMD=py -3"
) else (
    where python >nul 2>nul
    if %errorlevel%==0 (
        set "PYTHON_CMD=python"
    ) else (
        echo Python 3 was not found. Please install Python 3.10+ first.
        pause
        exit /b 1
    )
)

if not exist ".env" (
    if exist ".env.example" (
        echo [2/4] Creating .env from .env.example...
        copy /Y ".env.example" ".env" >nul
        echo .env has been created. Please update database and third-party settings, then run this script again.
        pause
        exit /b 0
    )
)

echo [2/4] Installing dependencies...
%PYTHON_CMD% -m pip install --upgrade pip
if errorlevel 1 (
    echo Failed to upgrade pip.
    pause
    exit /b 1
)

%PYTHON_CMD% -m pip install -r requirements.txt
if errorlevel 1 (
    echo Failed to install dependencies.
    pause
    exit /b 1
)

set "SERVER_PORT=8080"
if exist ".env" (
    for /f "usebackq tokens=1,* delims==" %%A in (".env") do (
        set "KEY=%%A"
        set "VALUE=%%B"
        if /I "!KEY!"=="SERVER_PORT" (
            set "SERVER_PORT=!VALUE!"
        )
    )
)

if "%SERVER_PORT%"=="" set "SERVER_PORT=8080"

echo [3/4] Running Django system check...
%PYTHON_CMD% manage.py check
if errorlevel 1 (
    echo Django check failed. Please review the error above.
    pause
    exit /b 1
)

echo [4/4] Starting backend on http://127.0.0.1:%SERVER_PORT% ...
%PYTHON_CMD% manage.py runserver 0.0.0.0:%SERVER_PORT%

echo Backend stopped.
pause
