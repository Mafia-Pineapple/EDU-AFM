# Builds dist\EDU-AFM Coarse Approach\EDU-AFM Coarse Approach.exe
# Run from PowerShell:  .\build.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv")) { python -m venv .venv }
$python = ".\.venv\Scripts\python.exe"

& $python -m pip install --quiet -r requirements.txt -r requirements-build.txt
if ($LASTEXITCODE -ne 0) { throw "Installing the requirements failed." }

& $python tools\make_icon.py
if ($LASTEXITCODE -ne 0) { throw "Rendering the icon failed." }

& $python -m PyInstaller --noconfirm --clean --windowed `
    --name "EDU-AFM Coarse Approach" `
    --icon "coarse_approach\assets\icon.ico" `
    --add-data "coarse_approach\assets;coarse_approach\assets" `
    run_app.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed." }

Write-Host ""
Write-Host "Built: dist\EDU-AFM Coarse Approach\EDU-AFM Coarse Approach.exe"
