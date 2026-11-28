@echo off
setlocal
cd /d "%~dp0"
python scripts\update_all_stores.py
if errorlevel 1 goto failed
echo Open http://127.0.0.1:8765 in your browser.
echo Press Ctrl+C to stop the local static preview.
python -m http.server 8765 --bind 127.0.0.1 --directory dist_static
exit /b %errorlevel%
:failed
echo Static build failed. Install Python 3.10 or newer and review the error above.
pause
exit /b 1
