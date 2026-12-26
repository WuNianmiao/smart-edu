@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
title 智教云 - 重置演示数据

echo.
echo This will DELETE the current local database and restore the demo data:
echo   24 students, 12 teachers, 15 courses.
echo.
set /p confirm=Type YES to continue: 
if /I not "%confirm%"=="YES" (
    echo Cancelled.
    pause
    exit /b 0
)

if exist "D:\python\python.exe" (
    "D:\python\python.exe" database.py --force
) else (
    where py >nul 2>nul
    if not errorlevel 1 (
        py -3 database.py --force
    ) else (
        python database.py --force
    )
)
echo.
pause
