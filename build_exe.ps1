$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    throw "Python virtual environment not found at .venv\Scripts\python.exe"
}

& $python -m pip install --upgrade pyinstaller

& $python -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --console `
    --name CisspPracticeHub `
    --add-data "app\templates;app\templates" `
    --add-data "app\static;app\static" `
    --add-data "data\cissp.db;data" `
    launcher.py
