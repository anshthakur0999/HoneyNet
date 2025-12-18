# Build all honeypot Docker images (Windows PowerShell)

Write-Host "🔨 Building Honeypot Images..." -ForegroundColor Cyan

# Telnet Honeypot
Write-Host "Building Telnet Honeypot..." -ForegroundColor Yellow
docker build -t honeypot-telnet ./honeypots/telnet

# SSH Honeypot
Write-Host "Building SSH Honeypot..." -ForegroundColor Yellow
docker build -t honeypot-ssh ./honeypots/ssh

# HTTP Camera Honeypot
Write-Host "Building HTTP Camera Honeypot..." -ForegroundColor Yellow
docker build -t honeypot-http-camera ./honeypots/http_camera

# MQTT Honeypot
Write-Host "Building MQTT Honeypot..." -ForegroundColor Yellow
docker build -t honeypot-mqtt ./honeypots/mqtt

# FTP Honeypot
Write-Host "Building FTP Honeypot..." -ForegroundColor Yellow
docker build -t honeypot-ftp ./honeypots/ftp

# HTTP Router Honeypot
Write-Host "Building HTTP Router Honeypot..." -ForegroundColor Yellow
docker build -t honeypot-http-router ./honeypots/http_router

# MySQL Honeypot
Write-Host "Building MySQL Honeypot..." -ForegroundColor Yellow
docker build -t honeypot-mysql ./honeypots/mysql

# Redis Honeypot
Write-Host "Building Redis Honeypot..." -ForegroundColor Yellow
docker build -t honeypot-redis ./honeypots/redis

# Elasticsearch Honeypot
Write-Host "Building Elasticsearch Honeypot..." -ForegroundColor Yellow
docker build -t honeypot-elasticsearch ./honeypots/elasticsearch

Write-Host ""
Write-Host "✅ All honeypot images built successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "Available images:" -ForegroundColor Cyan
docker images | Select-String honeypot

