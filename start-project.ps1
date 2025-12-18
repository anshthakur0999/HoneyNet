# IoT Honeypot Network - Start Script
# Run: .\start-project.ps1

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  IoT Honeypot Network - Starting...   " -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$projectRoot = $PSScriptRoot

# Step 1: Start Docker services (PostgreSQL & Redis)
Write-Host "[1/4] Starting Database & Redis..." -ForegroundColor Yellow
Set-Location $projectRoot
docker-compose up -d
Start-Sleep -Seconds 3

# Check if services are running
$dbRunning = docker ps --filter "name=honeypot-db" --format "{{.Names}}"
$redisRunning = docker ps --filter "name=honeypot-redis" --format "{{.Names}}"

if ($dbRunning -and $redisRunning) {
    Write-Host "      PostgreSQL & Redis started" -ForegroundColor Green
} else {
    Write-Host "      Error starting Docker services!" -ForegroundColor Red
    exit 1
}

# Step 2: Start Backend
Write-Host "[2/4] Starting Backend API..." -ForegroundColor Yellow
$env:DATABASE_URL = "postgresql://honeypot:honeypot_secret@localhost:5432/honeypot_network"
$env:REDIS_URL = "redis://localhost:6379"

Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$projectRoot\backend'; `$env:DATABASE_URL='postgresql://honeypot:honeypot_secret@localhost:5432/honeypot_network'; `$env:REDIS_URL='redis://localhost:6379'; python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"
Start-Sleep -Seconds 5
Write-Host "      Backend started on http://localhost:8000" -ForegroundColor Green

# Step 3: Start Frontend
Write-Host "[3/4] Starting Frontend..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$projectRoot\frontend'; npm run dev"
Start-Sleep -Seconds 5
Write-Host "      Frontend started on http://localhost:3000" -ForegroundColor Green

# Step 4: Start Honeypots
Write-Host "[4/4] Starting Honeypots..." -ForegroundColor Yellow
Start-Sleep -Seconds 3

try {
    python "$projectRoot\scripts\restart_honeypots.py"
    Write-Host "      Honeypots started" -ForegroundColor Green
} catch {
    Write-Host "      Could not auto-start honeypots. Start them manually from the dashboard." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  Project Started Successfully!        " -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "  Dashboard:    http://localhost:3000" -ForegroundColor White
Write-Host "  API Docs:     http://localhost:8000/docs" -ForegroundColor White
Write-Host "" -ForegroundColor White
Write-Host "  Honeypot Types Available:" -ForegroundColor Cyan
Write-Host "    - SSH, Telnet, FTP, MQTT" -ForegroundColor Gray
Write-Host "    - HTTP Camera, HTTP Router" -ForegroundColor Gray
Write-Host "    - MySQL, Redis, Elasticsearch" -ForegroundColor Gray
Write-Host ""
Write-Host "  To stop: .\stop-project.ps1" -ForegroundColor Gray
Write-Host ""

# Open browser
Start-Process "http://localhost:3000"

