@echo off
setlocal

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Python virtual environment not found at .venv\Scripts\python.exe
    echo.
    echo Run this from the project root after creating the virtual environment.
    pause
    exit /b 1
)

set "SITE_ADDRESS="
set "CLOUDFLARED_TUNNEL_TOKEN="

if exist ".env" (
    for /f "usebackq tokens=1,* delims==" %%A in (".env") do (
        if /i "%%A"=="SITE_ADDRESS" set "SITE_ADDRESS=%%B"
        if /i "%%A"=="CLOUDFLARED_TUNNEL_TOKEN" set "CLOUDFLARED_TUNNEL_TOKEN=%%B"
    )
)

if exist "tools\cloudflared\cloudflared.exe" if not "%CLOUDFLARED_TUNNEL_TOKEN%"=="" (
    echo CISSP Practice Hub
    if not "%SITE_ADDRESS%"=="" (
        echo Public URL: https://%SITE_ADDRESS%
    ) else (
        echo Public mode enabled through Cloudflare Tunnel.
    )
    echo.
    echo Starting Waitress + Cloudflare Tunnel...
    echo Close the spawned PowerShell windows to stop the public service.
    echo.
    powershell -NoExit -ExecutionPolicy Bypass -File ".\deploy\start_tunnel_stack.ps1"
    set "EXIT_CODE=%ERRORLEVEL%"
    if not "%EXIT_CODE%"=="0" (
        echo.
        echo Public launcher exited with code %EXIT_CODE%.
        pause
    )
    exit /b %EXIT_CODE%
)

echo Cloudflare Tunnel token or executable not found.
echo Falling back to local-only mode on http://127.0.0.1:5000
echo.

".venv\Scripts\python.exe" launcher.py
set "EXIT_CODE=%ERRORLEVEL%"

if not "%EXIT_CODE%"=="0" (
    echo.
    echo Launcher exited with code %EXIT_CODE%.
    pause
)

exit /b %EXIT_CODE%
