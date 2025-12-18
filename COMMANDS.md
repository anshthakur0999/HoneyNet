# IoT Honeypot Network - Commands

## 🚀 Starting the Project

### Step 1: Start Database & Redis (Docker)
```powershell
docker-compose up -d
```

### Step 2: Start Backend API
```powershell
cd backend
$env:DATABASE_URL='postgresql://honeypot:honeypot_secret@localhost:5432/honeypot_network'
$env:REDIS_URL='redis://localhost:6379'
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Step 3: Start Frontend (in a new terminal)
```powershell
cd frontend
npm run dev
```

### Step 4: Start Honeypots (via Dashboard or API)
Open http://localhost:3000/honeypots and click "Start" on each honeypot.

Or use the script:
```powershell
python scripts/restart_honeypots.py
```

---

## 🛑 Stopping the Project

### Stop Frontend
Press `Ctrl+C` in the frontend terminal

### Stop Backend
Press `Ctrl+C` in the backend terminal

### Stop All Honeypot Containers
```powershell
docker ps --filter "name=honeypot-" -q | ForEach-Object { docker stop $_ }
```

### Stop Database & Redis
```powershell
docker-compose down
```

### Stop Everything (Nuclear Option)
```powershell
docker-compose down
docker ps --filter "name=honeypot-" -q | ForEach-Object { docker stop $_ }
```

---

## 🔧 Useful Commands

### View Running Containers
```powershell
docker ps
```

### View Honeypot Logs
```powershell
# Telnet honeypot
docker logs -f honeypot-telnet-container-name

# Or find by filter
docker ps --filter "name=honeypot-" --format "{{.Names}}"
```

### View Backend Logs
Backend logs appear in the terminal where you started uvicorn.

### Run Attack Simulation
```powershell
python scripts/simulate_attacks.py --intensity medium
```

### Run Attack Demos (Per Honeypot Type)
```powershell
cd scripts/demos

# Run all demos
python run_all_demos.py

# Run specific honeypot demo
python run_all_demos.py --type ssh
python run_all_demos.py --type telnet
python run_all_demos.py --type http_camera
python run_all_demos.py --type http_router
python run_all_demos.py --type mysql
python run_all_demos.py --type redis
python run_all_demos.py --type elasticsearch
python run_all_demos.py --type mqtt
python run_all_demos.py --type ftp

# Quick demo (fewer attacks)
python run_all_demos.py --quick

# List available demos
python run_all_demos.py --list

# Run individual demo scripts with options
python demo_ssh.py --demo brute --count 20      # SSH brute force
python demo_mysql.py --demo sqli                 # SQL injection only
python demo_redis.py --demo webshell             # Redis webshell upload
python demo_http_camera.py --demo cve            # Camera CVE exploits
```

### Run Backend Tests
```powershell
cd backend
python -m pytest tests/ -v
```

### Run Frontend Tests
```powershell
cd frontend
npm test
```

### Rebuild Honeypot Images
```powershell
# Build all honeypot images (recommended)
.\scripts\build-honeypots.ps1

# Or build individually:
docker build -t honeypot-telnet ./honeypots/telnet
docker build -t honeypot-ssh ./honeypots/ssh
docker build -t honeypot-http-camera ./honeypots/http_camera
docker build -t honeypot-http-router ./honeypots/http_router
docker build -t honeypot-mqtt ./honeypots/mqtt
docker build -t honeypot-ftp ./honeypots/ftp
docker build -t honeypot-mysql ./honeypots/mysql
docker build -t honeypot-redis ./honeypots/redis
docker build -t honeypot-elasticsearch ./honeypots/elasticsearch
```

---

## 🌐 Access Points

| Service | URL |
|---------|-----|
| Dashboard | http://localhost:3000 |
| API Docs (Swagger) | http://localhost:8000/docs |
| API Docs (ReDoc) | http://localhost:8000/redoc |
| HTTP Camera Honeypot | http://localhost:8080 |
| HTTP Router Honeypot | http://localhost:8081 |

---

## 📊 Default Ports

| Service | Port |
|---------|------|
| Frontend | 3000 |
| Backend API | 8000 |
| PostgreSQL | 5432 |
| Redis Cache | 6379 |
| SSH Honeypot | 22 |
| Telnet Honeypot | 23 |
| FTP Honeypot | 21 |
| MQTT Honeypot | 1883 |
| HTTP Camera | 8080 |
| HTTP Router | 8081 |
| MySQL Honeypot | 3306 |
| Redis Honeypot | 6380 |
| Elasticsearch Honeypot | 9200 |

