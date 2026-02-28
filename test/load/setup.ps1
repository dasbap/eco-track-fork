<# 
.SYNOPSIS
    Setup script for EcoTrack Load Testing Environment

.DESCRIPTION
    Creates Python virtual environment and installs dependencies for Locust load testing.

.NOTES
    Execute from project root: .\test\load\setup.ps1
#>

param(
    [switch]$Force,
    [switch]$SkipVenv
)

$ErrorActionPreference = "Stop"
$VenvPath = ".\test\load\venv"
$RequirementsPath = ".\test\load\requirements.txt"

Write-Host "============================================" -ForegroundColor Cyan
Write-Host " EcoTrack Load Testing - Environment Setup" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan

# Check Python version
Write-Host "`n[1/4] Checking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "  Found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "  ERROR: Python not found. Please install Python 3.9+" -ForegroundColor Red
    exit 1
}

# Create virtual environment
Write-Host "`n[2/4] Creating virtual environment..." -ForegroundColor Yellow
if (Test-Path $VenvPath) {
    if ($Force) {
        Write-Host "  Removing existing venv..." -ForegroundColor Yellow
        Remove-Item -Recurse -Force $VenvPath
    } else {
        Write-Host "  Virtual environment already exists. Use -Force to recreate." -ForegroundColor Yellow
        $SkipVenv = $true
    }
}

if (-not $SkipVenv) {
    python -m venv $VenvPath
    Write-Host "  Virtual environment created at: $VenvPath" -ForegroundColor Green
}

# Activate virtual environment
Write-Host "`n[3/4] Activating virtual environment..." -ForegroundColor Yellow
$activateScript = Join-Path $VenvPath "Scripts\Activate.ps1"
if (Test-Path $activateScript) {
    & $activateScript
    Write-Host "  Virtual environment activated." -ForegroundColor Green
} else {
    Write-Host "  ERROR: Activation script not found." -ForegroundColor Red
    exit 1
}

# Install dependencies
Write-Host "`n[4/4] Installing dependencies..." -ForegroundColor Yellow
pip install --upgrade pip | Out-Null
pip install -r $RequirementsPath
Write-Host "  Dependencies installed successfully." -ForegroundColor Green

# Summary
Write-Host "`n============================================" -ForegroundColor Cyan
Write-Host " Setup Complete!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "`nTo activate the environment manually:"
Write-Host "  .\test\load\venv\Scripts\Activate.ps1" -ForegroundColor White
Write-Host "`nTo run Locust (UI mode):"
Write-Host "  cd test\load; locust -f locustfile.py" -ForegroundColor White
Write-Host "`nTo run Locust (headless, 100 users):"
Write-Host "  cd test\load; locust -f locustfile.py --headless -u 100 -r 10 -t 5m" -ForegroundColor White
