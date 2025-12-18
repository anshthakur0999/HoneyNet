# IoT Honeypot Network - Stop Script
# Run: .\stop-project.ps1

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  IoT Honeypot Network - Stopping...   " -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$projectRoot = $PSScriptRoot

# Step 1: Stop Honeypot Containers
Write-Host "[1/3] Stopping Honeypot Containers..." -ForegroundColor Yellow
$honeypotContainers = docker ps --filter "name=honeypot-" --format "{{.Names}}" | Where-Object { $_ -notmatch "honeypot-db|honeypot-redis" }

if ($honeypotContainers) {
    foreach ($container in $honeypotContainers) {
        docker stop $container 2>$null
        Write-Host "      Stopped: $container" -ForegroundColor Gray
    }
    Write-Host "      All honeypot containers stopped" -ForegroundColor Green
} else {
    Write-Host "      No honeypot containers running" -ForegroundColor Gray
}

# Step 2: Stop Backend & Frontend (PowerShell windows running uvicorn/npm)
Write-Host "[2/3] Stopping Backend & Frontend..." -ForegroundColor Yellow

# Find and stop uvicorn processes
$uvicornProcesses = Get-Process -Name "python" -ErrorAction SilentlyContinue | Where-Object {
    $_.CommandLine -match "uvicorn"
}
if ($uvicornProcesses) {
    $uvicornProcesses | Stop-Process -Force
    Write-Host "      Backend stopped" -ForegroundColor Green
} else {
    Write-Host "      Backend not running" -ForegroundColor Gray
}

# Find and stop node processes (frontend)
$nodeProcesses = Get-Process -Name "node" -ErrorAction SilentlyContinue
if ($nodeProcesses) {
    $nodeProcesses | Stop-Process -Force
    Write-Host "      Frontend stopped" -ForegroundColor Green
} else {
    Write-Host "      Frontend not running" -ForegroundColor Gray
}

# Step 3: Stop Docker services
Write-Host "[3/3] Stopping Database & Redis..." -ForegroundColor Yellow
Set-Location $projectRoot
docker-compose down

Write-Host "      Docker services stopped" -ForegroundColor Green

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  Project Stopped Successfully!        " -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "  To start again: .\start-project.ps1" -ForegroundColor Gray
Write-Host ""

