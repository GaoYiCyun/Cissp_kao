@echo off
title CISSP Practice Hub Diagnostic Tool
echo CISSP Practice Hub - Diagnostic Tool
echo ====================================
echo.

echo [1/4] Checking Python Virtual Environment...
if exist ".venv\Scripts\python.exe" (
    echo [OK] Virtual environment found.
) else (
    echo [FAIL] Virtual environment NOT found at .venv\Scripts\python.exe.
)
echo.

echo [2/4] Checking Cloudflared Executable...
if exist "tools\cloudflared\cloudflared.exe" (
    echo [OK] cloudflared.exe found.
    echo Version:
    "tools\cloudflared\cloudflared.exe" --version
) else (
    echo [FAIL] cloudflared.exe NOT found at tools\cloudflared\cloudflared.exe.
)
echo.

echo [3/4] Checking Port 8000 (Waitress)...
netstat -ano | findstr :8000 >nul
if %ERRORLEVEL% equ 0 (
    echo [WARNING] Port 8000 is currently occupied! Waitress might fail to start.
    echo Occupation details:
    netstat -ano | findstr :8000
) else (
    echo [OK] Port 8000 is free.
)
echo.

echo [4/4] Checking Port 5000 (Local Dev)...
netstat -ano | findstr :5000 >nul
if %ERRORLEVEL% equ 0 (
    echo [WARNING] Port 5000 is currently occupied!
    echo Occupation details:
    netstat -ano | findstr :5000
) else (
    echo [OK] Port 5000 is free.
)
echo.

echo ====================================
echo Diagnostics complete. Press any key to close.
pause >nul
