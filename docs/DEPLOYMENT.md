# Deployment Guide

This guide covers deploying the IoT Honeypot Network in various environments.

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Development Deployment](#development-deployment)
3. [Docker Compose Deployment](#docker-compose-deployment)
4. [Production Deployment](#production-deployment)
5. [Cloud Deployment](#cloud-deployment)
6. [Security Considerations](#security-considerations)
7. [Monitoring & Maintenance](#monitoring--maintenance)

---

## Prerequisites

### Required Software

| Software | Version | Purpose |
|----------|---------|---------|
| Docker | 20.10+ | Container runtime |
| Docker Compose | 2.0+ | Container orchestration |
| Python | 3.10+ | Backend (if not using Docker) |
| Node.js | 18+ | Frontend (if not using Docker) |
| PostgreSQL | 13+ | Database |
| Redis | 6+ | Caching & pub/sub |

### System Requirements

**Development**
- 4GB RAM minimum
- 10GB disk space
- 2 CPU cores

**Production**
- 8GB RAM recommended
- 50GB disk space (attacks grow over time)
- 4+ CPU cores
- SSD storage for database

---

## Development Deployment

### Quick Start

```powershell
# Clone and navigate
cd c:\Projects\Major Project

# Start infrastructure
docker-compose up -d postgres redis

# Start backend (Terminal 1)
cd backend
$env:DATABASE_URL='postgresql://honeypot:honeypot_secret@localhost:5432/honeypot_network'
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Start frontend (Terminal 2)
cd frontend
npm install
npm run dev
```

### Environment Variables

**Backend** (`backend/app/config.py`)
```bash
DATABASE_URL=postgresql://user:pass@localhost:5432/honeypot_network
REDIS_URL=redis://localhost:6379/0
LOG_LEVEL=INFO
```

**Frontend** (`.env.local`)
```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```

---

## Docker Compose Deployment

### Full Stack

```powershell
# Build and start everything
docker-compose up -d --build

# Check status
docker-compose ps

# View logs
docker-compose logs -f backend
```

### docker-compose.yml Overview

```yaml
services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: honeypot_network
      POSTGRES_USER: honeypot
      POSTGRES_PASSWORD: honeypot_secret
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  backend:
    build: ./backend
    environment:
      DATABASE_URL: postgresql://honeypot:honeypot_secret@postgres:5432/honeypot_network
      REDIS_URL: redis://redis:6379/0
    ports:
      - "8000:8000"
    depends_on:
      - postgres
      - redis

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    depends_on:
      - backend
```

### Data Persistence

Database data is stored in Docker volumes:
```powershell
# List volumes
docker volume ls

# Backup database
docker exec honeypot_postgres pg_dump -U honeypot honeypot_network > backup.sql

# Restore database
docker exec -i honeypot_postgres psql -U honeypot honeypot_network < backup.sql
```

---

## Production Deployment

### Pre-Deployment Checklist

- [ ] Change all default passwords
- [ ] Set up SSL/TLS certificates
- [ ] Configure firewall rules
- [ ] Set up database backups
- [ ] Configure log rotation
- [ ] Set up monitoring/alerting
- [ ] Review honeypot port exposure

### Recommended Architecture

```
                    ┌──────────────┐
                    │   Nginx      │
                    │   Reverse    │
                    │   Proxy      │
                    └──────┬───────┘
                           │
           ┌───────────────┼───────────────┐
           │               │               │
    ┌──────┴─────┐  ┌──────┴─────┐  ┌──────┴─────┐
    │  Frontend  │  │  Backend   │  │ Honeypots  │
    │  (Next.js) │  │  (FastAPI) │  │ Containers │
    └────────────┘  └──────┬─────┘  └────────────┘
                           │
                    ┌──────┴───────┐
                    │   PostgreSQL │
                    │   + Redis    │
                    └──────────────┘
```

### Nginx Configuration

```nginx
# /etc/nginx/sites-available/honeypot

upstream backend {
    server 127.0.0.1:8000;
}

upstream frontend {
    server 127.0.0.1:3000;
}

server {
    listen 443 ssl http2;
    server_name honeypot.yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/honeypot.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/honeypot.yourdomain.com/privkey.pem;

    # Frontend
    location / {
        proxy_pass http://frontend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    # Backend API
    location /api/ {
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    # WebSocket
    location /socket.io/ {
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```

### Database Configuration

```ini
# postgresql.conf optimizations

# Memory
shared_buffers = 256MB
effective_cache_size = 1GB
work_mem = 4MB

# Connections
max_connections = 100

# WAL
wal_buffers = 16MB
checkpoint_completion_target = 0.9

# Logging
log_statement = 'mod'
log_duration = on
```

### Systemd Services

**Backend Service** (`/etc/systemd/system/honeypot-backend.service`)
```ini
[Unit]
Description=Honeypot Network Backend
After=network.target postgresql.service redis.service

[Service]
Type=simple
User=honeypot
WorkingDirectory=/opt/honeypot/backend
Environment=DATABASE_URL=postgresql://...
ExecStart=/opt/honeypot/backend/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

**Frontend Service** (`/etc/systemd/system/honeypot-frontend.service`)
```ini
[Unit]
Description=Honeypot Network Frontend
After=network.target

[Service]
Type=simple
User=honeypot
WorkingDirectory=/opt/honeypot/frontend
ExecStart=/usr/bin/npm start
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

---

## Cloud Deployment

### AWS Deployment

**Architecture**
- EC2 or ECS for containers
- RDS PostgreSQL
- ElastiCache Redis
- Application Load Balancer
- CloudWatch for monitoring

**ECS Task Definition**
```json
{
  "family": "honeypot-backend",
  "networkMode": "awsvpc",
  "containerDefinitions": [
    {
      "name": "backend",
      "image": "your-ecr/honeypot-backend:latest",
      "portMappings": [
        {"containerPort": 8000, "protocol": "tcp"}
      ],
      "environment": [
        {"name": "DATABASE_URL", "value": "postgresql://..."}
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/honeypot",
          "awslogs-region": "us-east-1"
        }
      }
    }
  ]
}
```

### Azure Deployment

**Architecture**
- Azure Container Instances or AKS
- Azure Database for PostgreSQL
- Azure Cache for Redis
- Application Gateway

### DigitalOcean Deployment

```bash
# Create droplet with Docker
doctl compute droplet create honeypot \
  --image docker-20-04 \
  --size s-2vcpu-4gb \
  --region nyc1

# Use managed database
doctl databases create honeypot-db \
  --engine pg \
  --size db-s-1vcpu-1gb
```

---

## Security Considerations

### Network Security

```bash
# UFW firewall rules
ufw default deny incoming
ufw default allow outgoing

# Allow management ports (restrict to your IP)
ufw allow from YOUR_IP to any port 22    # SSH
ufw allow from YOUR_IP to any port 3000  # Frontend
ufw allow from YOUR_IP to any port 8000  # API

# Allow honeypot ports (open to internet)
ufw allow 2222/tcp   # SSH honeypot
ufw allow 2323/tcp   # Telnet honeypot
ufw allow 8080/tcp   # HTTP honeypot
# etc.

ufw enable
```

### Container Isolation

```yaml
# docker-compose.override.yml for production
services:
  honeypot-ssh:
    security_opt:
      - no-new-privileges:true
    cap_drop:
      - ALL
    read_only: true
    tmpfs:
      - /tmp
    networks:
      - honeypot-net
    # Limit resources
    deploy:
      resources:
        limits:
          cpus: '0.5'
          memory: 256M
```

### Database Security

```sql
-- Create read-only user for analytics
CREATE USER analytics_reader WITH PASSWORD 'secure_password';
GRANT CONNECT ON DATABASE honeypot_network TO analytics_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO analytics_reader;
```

### Secrets Management

**Development**: `.env` files (git-ignored)

**Production Options**:
- Docker Secrets
- HashiCorp Vault
- AWS Secrets Manager
- Azure Key Vault

```yaml
# Docker Compose with secrets
services:
  backend:
    secrets:
      - db_password
    environment:
      DATABASE_URL: postgresql://honeypot:${DB_PASSWORD}@postgres/honeypot_network

secrets:
  db_password:
    external: true
```

---

## Monitoring & Maintenance

### Health Checks

```yaml
# docker-compose.yml
services:
  backend:
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
```

### Log Management

```bash
# Docker log rotation
# /etc/docker/daemon.json
{
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "10m",
    "max-file": "3"
  }
}

# View logs
docker-compose logs -f --tail=100 backend
```

### Database Maintenance

```sql
-- Vacuum and analyze (run weekly)
VACUUM ANALYZE attack_events;
VACUUM ANALYZE honeypots;

-- Check table sizes
SELECT relname, pg_size_pretty(pg_total_relation_size(relid))
FROM pg_catalog.pg_statio_user_tables
ORDER BY pg_total_relation_size(relid) DESC;
```

### Backup Strategy

```bash
#!/bin/bash
# backup.sh - Run daily via cron

DATE=$(date +%Y%m%d)
BACKUP_DIR=/backups

# Database backup
docker exec postgres pg_dump -U honeypot honeypot_network | gzip > $BACKUP_DIR/db_$DATE.sql.gz

# Keep last 30 days
find $BACKUP_DIR -name "db_*.sql.gz" -mtime +30 -delete
```

### Pruning Old Attacks

```python
# scripts/prune_attacks.py
import asyncio
from datetime import datetime, timedelta
from sqlalchemy import delete
from app.database import async_session
from app.models import AttackEvent

async def prune_old_attacks(days=90):
    """Delete attacks older than specified days."""
    async with async_session() as session:
        cutoff = datetime.utcnow() - timedelta(days=days)
        result = await session.execute(
            delete(AttackEvent).where(AttackEvent.timestamp < cutoff)
        )
        await session.commit()
        print(f"Deleted {result.rowcount} attacks older than {days} days")

asyncio.run(prune_old_attacks())
```

---

## Troubleshooting

### Container Won't Start

```bash
# Check logs
docker logs honeypot_backend --tail=100

# Check if port is in use
netstat -tulpn | grep 8000

# Verify database connection
docker exec honeypot_backend python -c "from app.database import engine; print('OK')"
```

### Database Connection Issues

```bash
# Test connectivity
docker exec honeypot_backend python -c "
import asyncio
import asyncpg

async def test():
    conn = await asyncpg.connect('postgresql://...')
    print(await conn.fetchval('SELECT 1'))

asyncio.run(test())
"
```

### Memory Issues

```bash
# Check container memory usage
docker stats --no-stream

# Increase limits in docker-compose
services:
  backend:
    deploy:
      resources:
        limits:
          memory: 1G
```

---

## Upgrade Procedures

### Minor Updates

```bash
# Pull latest code
git pull origin main

# Rebuild and restart
docker-compose build --no-cache
docker-compose up -d
```

### Database Migrations

```bash
# Backend uses Alembic for migrations
cd backend
alembic upgrade head
```

### Rolling Updates (Zero Downtime)

```bash
# Scale up new version
docker-compose up -d --scale backend=2 --no-recreate

# Wait for health check
sleep 30

# Remove old container
docker stop honeypot_backend_1
docker rm honeypot_backend_1
```
