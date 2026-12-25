@echo off
cd /d "%~dp0"
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [MoodJar] Python not found. Please install Python 3.8+ and add it to PATH.
    pause
    exit /b 1
)
python main.py
