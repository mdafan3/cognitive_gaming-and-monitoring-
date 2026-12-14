@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv
    if errorlevel 1 (
        echo Could not create the virtual environment. Install Python 3 and try again.
        pause
        exit /b 1
    )
)

".venv\Scripts\python.exe" -c "import flask, flask_sqlalchemy, flask_cors, itsdangerous" >nul 2>nul
if errorlevel 1 (
    echo Installing required packages...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Package installation failed. Check your internet connection and try again.
        pause
        exit /b 1
    )
)

echo Starting Smriti. Open http://127.0.0.1:5058 in your browser.
".venv\Scripts\python.exe" app.py
if errorlevel 1 (
    echo Smriti stopped with an error.
    pause
    exit /b 1
)
