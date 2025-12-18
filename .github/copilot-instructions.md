# Copilot Instructions for IoT Honeypot Network

## Architecture Overview

This is a full-stack honeypot network application with three main layers:

1. **Frontend** (Next.js 14 + TypeScript) - Dashboard at `frontend/app/`, components at `frontend/components/`
2. **Backend** (FastAPI + SQLAlchemy) - REST API + WebSocket at `backend/app/`
3. **Honeypots** (Python containers) - Each type in `honeypots/{type}/honeypot.py`

**Data flow**: Honeypots → POST to `/api/attacks/log` (by port lookup) → PostgreSQL → WebSocket broadcast → Frontend

## Critical Patterns

### Adding a New Honeypot Type
When adding a honeypot type, update ALL of these in sync:
```
backend/app/models.py          → HoneypotType enum
backend/app/routers/honeypots.py → DEFAULT_INTERNAL_PORTS dict
backend/app/services/docker_manager.py → HONEYPOT_IMAGES + HONEYPOT_INTERNAL_PORTS dicts
honeypots/{type}/              → Dockerfile + honeypot.py
```

### Honeypot-to-API Communication
Honeypots identify themselves by external port, not ID. See pattern in `honeypots/ssh/honeypot.py`:
```python
HONEYPOT_EXTERNAL_PORT = int(os.getenv("HONEYPOT_EXTERNAL_PORT", ...))
data = {"honeypot_port": HONEYPOT_EXTERNAL_PORT, "source_ip": ..., "attack_type": ...}
await client.post(f"{API_URL}/api/attacks/log", json=data)
```

### Database Models
- `Honeypot`: UUID primary key, tracks `port` (external) and `internal_port` (container)
- `AttackEvent`: Links to honeypot via FK, stores `source_ip`, `credentials`, `command`
- `AttackerProfile`: Aggregates attacker behavior across honeypots by IP

## Commands

### Development Startup (3 terminals)
```powershell
# Terminal 1: Infrastructure
docker-compose up -d

# Terminal 2: Backend
cd backend
$env:DATABASE_URL='postgresql://honeypot:honeypot_secret@localhost:5432/honeypot_network'
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 3: Frontend
cd frontend
npm run dev
```

### Testing
```powershell
# Backend tests (uses in-memory SQLite, mocks Docker)
cd backend
python -m pytest tests/ -v

# Frontend tests
cd frontend
npm test

# Simulate attacks for testing
python scripts/simulate_attacks.py --intensity medium
```

## Test Conventions

**Backend tests** (`backend/tests/`):
- Use `conftest.py` fixtures: `async_session`, `client`, `mock_docker_manager`
- Tests use in-memory SQLite via `TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"`
- Router tests should use `AsyncClient` with `ASGITransport`

**Frontend tests** (`frontend/__tests__/`):
- Jest + React Testing Library
- API mocks in test files, not global

## API Response Patterns

List endpoints return structured responses:
```python
# Correct pattern
{"honeypots": [...], "total": 5}
{"attacks": [...], "total": 100, "page": 1, "page_size": 50}
```

## Key Files Reference

| Purpose | Location |
|---------|----------|
| API routes | `backend/app/routers/{honeypots,attacks,analytics}.py` |
| Pydantic schemas | `backend/app/schemas.py` |
| Docker management | `backend/app/services/docker_manager.py` |
| Frontend API client | `frontend/lib/api.ts` |
| WebSocket client | `frontend/lib/socket.ts` |
| Test fixtures | `backend/tests/conftest.py` |
