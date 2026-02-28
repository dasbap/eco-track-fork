<#
.SYNOPSIS
    Run Locust load tests for EcoTrack

.DESCRIPTION
    Wrapper script to easily run Locust tests with common configurations.

.PARAMETER Mode
    Test mode: 'ui' for web interface, 'headless' for CLI

.PARAMETER Users
    Number of concurrent users (default: 100)

.PARAMETER SpawnRate
    Users spawned per second (default: 10)

.PARAMETER Duration
    Test duration (default: 5m)

.PARAMETER Host
    Target host URL (default: http://localhost:8000)

.EXAMPLE
    .\run_tests.ps1 -Mode ui

.EXAMPLE
    .\run_tests.ps1 -Mode headless -Users 200 -Duration 10m
#>

param(
    [ValidateSet("ui", "headless")]
    [string]$Mode = "ui",
    
    [int]$Users = 100,
    [int]$SpawnRate = 10,
    [string]$Duration = "5m",
    [string]$Host = "http://localhost:8000"
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvActivate = Join-Path $ScriptDir "venv\Scripts\Activate.ps1"
$LocustFile = Join-Path $ScriptDir "locustfile.py"

Write-Host "============================================" -ForegroundColor Cyan
Write-Host " EcoTrack Load Testing - Locust Runner" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan

# Check if venv exists
if (-not (Test-Path $VenvActivate)) {
    Write-Host "ERROR: Virtual environment not found." -ForegroundColor Red
    Write-Host "Run setup.ps1 first to create the environment." -ForegroundColor Yellow
    exit 1
}

# Activate venv
Write-Host "`nActivating virtual environment..." -ForegroundColor Yellow
& $VenvActivate

# Set environment variable
$env:LOCUST_HOST = $Host

Write-Host "`nConfiguration:" -ForegroundColor Yellow
Write-Host "  Mode: $Mode"
Write-Host "  Host: $Host"
Write-Host "  Users: $Users"
Write-Host "  Spawn Rate: $SpawnRate/s"
Write-Host "  Duration: $Duration"

# Run Locust
Write-Host "`n============================================" -ForegroundColor Cyan
Write-Host " Starting Locust..." -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Cyan

Push-Location $ScriptDir
try {
    if ($Mode -eq "ui") {
        Write-Host "`nLocust Web UI: http://localhost:8089" -ForegroundColor Cyan
        Write-Host "Press Ctrl+C to stop.`n" -ForegroundColor Yellow
        locust -f locustfile.py --host $Host
    } else {
        $timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
        $reportHtml = "reports\report_$timestamp.html"
        $reportCsv = "reports\stats_$timestamp"
        
        # Create reports directory
        if (-not (Test-Path "reports")) {
            New-Item -ItemType Directory -Path "reports" | Out-Null
        }
        
        Write-Host "`nRunning headless test..." -ForegroundColor Yellow
        locust -f locustfile.py `
            --headless `
            --host $Host `
            -u $Users `
            -r $SpawnRate `
            -t $Duration `
            --html $reportHtml `
            --csv $reportCsv
        
        Write-Host "`n============================================" -ForegroundColor Cyan
        Write-Host " Test Complete!" -ForegroundColor Green
        Write-Host "============================================" -ForegroundColor Cyan
        Write-Host "Reports generated:"
        Write-Host "  HTML: $reportHtml"
        Write-Host "  CSV:  $reportCsv*.csv"
    }
} finally {
    Pop-Location
}
