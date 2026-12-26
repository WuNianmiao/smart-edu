@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
title 智教云 - 智慧教育管理展示系统

if exist "D:\python\python.exe" (
    "D:\python\python.exe" app.py %*
) else (
    where py >nul 2>nul
    if not errorlevel 1 (
        py -3 app.py %*
    ) else (
        python app.py %*
    )
)

if errorlevel 1 pause
