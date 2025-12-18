# 🛡️ IoT Honeypot Network

A next-generation honeypot network for IoT devices - deploy simulated vulnerable IoT devices to attract and analyze attacker behavior.

## 📚 Documentation

| Document | Description |
|----------|-------------|
| [User Guide](docs/USER_GUIDE.md) | Complete guide for using the platform |
| [API Reference](docs/API_REFERENCE.md) | REST API documentation |
| [Deployment Guide](docs/DEPLOYMENT.md) | Production deployment instructions |
| [Honeypot Development](docs/HONEYPOT_DEVELOPMENT.md) | Creating new honeypot types |
| [Commands Reference](COMMANDS.md) | Quick command reference |

---

![Dashboard Preview](docs/dashboard-preview.png)

## 🎯 Project Overview

This is a comprehensive web application that allows you to:
- **Deploy honeypots** simulating various IoT devices (IP cameras, routers, smart devices)
- **Capture attacks** in real-time including login attempts, commands, and exploits
- **Analyze behavior** with detailed analytics and attacker profiling
- **Monitor activity** through a beautiful, real-time dashboard

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Frontend (Next.js)                           │
│                   Dashboard • Honeypots • Analytics                 │
└─────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        Backend (FastAPI)                            │
│               REST API • WebSocket • Docker Manager                 │
└─────────────────────────────────────────────────────────────────────┘
                                   │
                    ┌──────────────┼──────────────┐
                    ▼              ▼              ▼
             ┌──────────┐   ┌──────────┐   ┌──────────┐
             │PostgreSQL│   │  Redis   │   │  Docker  │
             └──────────┘   └──────────┘   └──────────┘
                                                │
                    ┌───────────────────────────┴────────────────────┐
                    ▼                    ▼                           ▼
            ┌─────────────┐      ┌─────────────┐              ┌─────────────┐
            │   Telnet    │      │     SSH     │              │ HTTP Camera │
            │  Honeypot   │      │  Honeypot   │              │  Honeypot   │
            └─────────────┘      └─────────────┘              └─────────────┘
```

## 🛠️ Tech Stack

| Component | Technology |
|-----------|------------|
| Frontend | Next.js 14, React, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI, SQLAlchemy, Socket.IO |
| Database | PostgreSQL |
| Cache | Redis |
| Containerization | Docker, Docker Compose |
| Charts | Recharts |

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- Node.js 18+ (for local development)
- Python 3.11+ (for local development)

### 1. Clone and Setup

```bash
# Clone the repository
git clone <your-repo-url>
cd honeypot-network

# Copy environment file
cp .env.example .env
```

### 2. Build Honeypot Images

```bash
# Build the honeypot Docker images
docker build -t honeypot-telnet ./honeypots/telnet
docker build -t honeypot-ssh ./honeypots/ssh
docker build -t honeypot-http-camera ./honeypots/http_camera
```

### 3. Start the Application

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f
```

### 4. Access the Dashboard

Open your browser and navigate to:
- **Dashboard**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs

## 📁 Project Structure

```
honeypot-network/
├── docker-compose.yml          # Main orchestration
├── .env.example                # Environment template
│
├── backend/                    # FastAPI Backend
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py            # Application entry
│       ├── config.py          # Configuration
│       ├── database.py        # Database setup
│       ├── models.py          # SQLAlchemy models
│       ├── schemas.py         # Pydantic schemas
│       ├── routers/           # API routes
│       │   ├── honeypots.py
│       │   ├── attacks.py
│       │   └── analytics.py
│       └── services/          # Business logic
│           ├── docker_manager.py
│           └── attack_logger.py
│
├── frontend/                   # Next.js Frontend
│   ├── Dockerfile
│   ├── package.json
│   ├── app/                   # Pages
│   │   ├── page.tsx           # Dashboard
│   │   ├── honeypots/
│   │   ├── attacks/
│   │   └── analytics/
│   ├── components/            # React components
│   │   ├── ui/               # Base UI components
│   │   ├── layout/           # Layout components
│   │   ├── dashboard/        # Dashboard widgets
│   │   └── honeypots/        # Honeypot components
│   └── lib/                   # Utilities
│       ├── api.ts            # API client
│       ├── socket.ts         # WebSocket client
│       └── utils.ts          # Helper functions
│
└── honeypots/                  # Honeypot Implementations
    ├── telnet/                # Telnet honeypot
    │   ├── Dockerfile
    │   └── honeypot.py
    ├── ssh/                   # SSH honeypot
    │   ├── Dockerfile
    │   └── honeypot.py
    └── http_camera/           # HTTP camera honeypot
        ├── Dockerfile
        └── app.py
```

## 🎮 Usage

### Deploying a Honeypot

1. Navigate to the **Honeypots** page
2. Click **Deploy Honeypot**
3. Select a honeypot type (Telnet, SSH, HTTP Camera)
4. Configure the port and name
5. Click **Deploy**

The honeypot will start automatically and begin capturing attacks.

### Viewing Attacks

- **Dashboard**: Real-time attack feed and statistics
- **Attack Logs**: Detailed view with filtering and search
- **Analytics**: Patterns, trends, and credential analysis

## 🔒 Security Considerations

⚠️ **Important**: This application intentionally attracts attackers!

1. **Network Isolation**: Run honeypots on an isolated network/VLAN
2. **Firewall Rules**: Limit outbound connections from honeypots
3. **Access Control**: Secure the dashboard with strong authentication
4. **Legal Compliance**: Ensure you comply with local laws regarding logging

## 📊 Honeypot Types

| Type | Description | Default Port |
|------|-------------|--------------|
| Telnet | Simulates vulnerable IoT routers | 23 |
| SSH | Captures brute-force attempts | 22 |
| HTTP Camera | Fake IP camera web interface | 8080 |
| MQTT | IoT message broker (planned) | 1883 |

## 🔧 Development

### Backend Development

```bash
cd backend
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt
uvicorn app.main:socket_app --reload --host 0.0.0.0 --port 8000
```

### Frontend Development

```bash
cd frontend
npm install
npm run dev
```

### Running Tests

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

## 📝 API Endpoints

### Honeypots
- `GET /api/honeypots` - List all honeypots
- `POST /api/honeypots` - Create new honeypot
- `DELETE /api/honeypots/{id}` - Delete honeypot
- `POST /api/honeypots/{id}/start` - Start honeypot
- `POST /api/honeypots/{id}/stop` - Stop honeypot

### Attacks
- `GET /api/attacks` - List attacks (with filtering)
- `GET /api/attacks/recent` - Get recent attacks
- `POST /api/attacks/log` - Log attack (internal)

### Analytics
- `GET /api/analytics/summary` - Dashboard statistics
- `GET /api/analytics/attacks-over-time` - Time series data
- `GET /api/analytics/credentials-tried` - Common credentials

## 🤝 Contributing

Contributions are welcome! Please read the contributing guidelines before submitting a pull request.

## 📄 License

This project is for educational and research purposes. Use responsibly and ethically.

---

Built with ❤️ for cybersecurity research

