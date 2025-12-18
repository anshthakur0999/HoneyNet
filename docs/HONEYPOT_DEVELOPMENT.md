# Honeypot Development Guide

This guide explains how to create new honeypot types for the IoT Honeypot Network.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Creating a New Honeypot](#creating-a-new-honeypot)
3. [Honeypot Template](#honeypot-template)
4. [Reporting Attacks](#reporting-attacks)
5. [Testing Your Honeypot](#testing-your-honeypot)
6. [Best Practices](#best-practices)

---

## Architecture Overview

### How Honeypots Work

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│    Attacker     │────▶│   Honeypot      │────▶│   Backend API   │
│                 │     │   Container     │     │   /api/attacks  │
└─────────────────┘     └─────────────────┘     └────────┬────────┘
                                                         │
                                                         ▼
                                                ┌─────────────────┐
                                                │   PostgreSQL    │
                                                │   + WebSocket   │
                                                └─────────────────┘
```

1. **Attackers connect** to honeypot containers on exposed ports
2. **Honeypots simulate** vulnerable services and capture attack data
3. **Attack data is POSTed** to the backend API via `/api/attacks/log`
4. **Backend stores** the attack and broadcasts via WebSocket

### Key Concepts

- **External Port**: Port exposed to attackers (configurable per deployment)
- **Internal Port**: Port the container listens on (fixed per honeypot type)
- **Port Mapping**: External port maps to internal port via Docker

---

## Creating a New Honeypot

### Step 1: Update Backend Enum

Add your honeypot type to [backend/app/models.py](../backend/app/models.py):

```python
class HoneypotType(enum.Enum):
    # ... existing types ...
    YOUR_TYPE = "YOUR_TYPE"  # Use UPPERCASE
```

### Step 2: Configure Default Ports

Update [backend/app/routers/honeypots.py](../backend/app/routers/honeypots.py):

```python
DEFAULT_INTERNAL_PORTS: Dict[HoneypotType, int] = {
    # ... existing ports ...
    HoneypotType.YOUR_TYPE: 1234,  # Your default internal port
}
```

### Step 3: Register Docker Configuration

Update [backend/app/services/docker_manager.py](../backend/app/services/docker_manager.py):

```python
HONEYPOT_IMAGES: Dict[str, str] = {
    # ... existing images ...
    "your_type": "honeypot-your-type:latest",
}

HONEYPOT_INTERNAL_PORTS: Dict[str, int] = {
    # ... existing ports ...
    "your_type": 1234,
}
```

### Step 4: Create Honeypot Directory

```
honeypots/
└── your_type/
    ├── Dockerfile
    ├── honeypot.py
    └── requirements.txt (if needed)
```

### Step 5: Implement the Honeypot

Create `honeypots/your_type/honeypot.py` (see template below).

### Step 6: Create Dockerfile

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy honeypot code
COPY honeypot.py .

# Expose internal port
EXPOSE 1234

# Run honeypot
CMD ["python", "honeypot.py"]
```

### Step 7: Build the Image

```powershell
cd honeypots/your_type
docker build -t honeypot-your-type:latest .
```

---

## Honeypot Template

Use this template for new honeypots:

```python
#!/usr/bin/env python3
"""
Your Type Honeypot
==================
Simulates a vulnerable [service] to capture [attack type] attempts.
"""

import asyncio
import os
import logging
from datetime import datetime
import httpx

# Configuration from environment
API_URL = os.getenv("HONEYPOT_API_URL", "http://host.docker.internal:8000")
HONEYPOT_EXTERNAL_PORT = int(os.getenv("HONEYPOT_EXTERNAL_PORT", "1234"))
INTERNAL_PORT = 1234  # Fixed internal port

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def log_attack(
    source_ip: str,
    source_port: int,
    attack_type: str,
    credentials: dict = None,
    command: str = None,
    payload: str = None
):
    """Report attack to the backend API."""
    attack_data = {
        "honeypot_port": HONEYPOT_EXTERNAL_PORT,
        "source_ip": source_ip,
        "source_port": source_port,
        "attack_type": attack_type,
        "protocol": "your_protocol",  # e.g., "tcp", "http", "mqtt"
    }
    
    if credentials:
        attack_data["credentials"] = credentials
    if command:
        attack_data["command"] = command
    if payload:
        attack_data["payload"] = payload[:1000]  # Limit payload size
    
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(
                f"{API_URL}/api/attacks/log",
                json=attack_data
            )
            if response.status_code == 201:
                logger.info(f"Attack logged: {attack_type} from {source_ip}")
            else:
                logger.error(f"Failed to log attack: {response.status_code}")
    except Exception as e:
        logger.error(f"Error logging attack: {e}")


async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    """Handle individual client connections."""
    peer = writer.get_extra_info('peername')
    source_ip = peer[0] if peer else "unknown"
    source_port = peer[1] if peer else 0
    
    logger.info(f"Connection from {source_ip}:{source_port}")
    
    try:
        # Send banner/welcome message
        writer.write(b"Welcome to Fake Service v1.0\r\n")
        await writer.drain()
        
        # Example: Read and process commands
        while True:
            data = await asyncio.wait_for(reader.readline(), timeout=60.0)
            if not data:
                break
            
            command = data.decode('utf-8', errors='ignore').strip()
            logger.info(f"Received command: {command}")
            
            # Log the attack
            await log_attack(
                source_ip=source_ip,
                source_port=source_port,
                attack_type="command_execution",
                command=command
            )
            
            # Send fake response
            writer.write(b"OK\r\n")
            await writer.drain()
            
    except asyncio.TimeoutError:
        logger.info(f"Connection timeout from {source_ip}")
    except Exception as e:
        logger.error(f"Error handling client: {e}")
    finally:
        writer.close()
        await writer.wait_closed()


async def main():
    """Start the honeypot server."""
    server = await asyncio.start_server(
        handle_client,
        host='0.0.0.0',
        port=INTERNAL_PORT
    )
    
    logger.info(f"Honeypot started on port {INTERNAL_PORT}")
    logger.info(f"External port: {HONEYPOT_EXTERNAL_PORT}")
    logger.info(f"API URL: {API_URL}")
    
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
```

---

## Reporting Attacks

### Attack Data Schema

```python
{
    # Required
    "honeypot_port": 2222,      # External port (for honeypot lookup)
    "source_ip": "192.168.1.1", # Attacker's IP
    "attack_type": "brute_force", # Classification
    
    # Optional
    "source_port": 54321,       # Attacker's source port
    "protocol": "ssh",          # Network protocol
    "credentials": {            # Login attempts
        "username": "admin",
        "password": "password123"
    },
    "command": "ls -la",        # Executed commands
    "payload": "raw data"       # Raw attack payload
}
```

### Attack Types

Use consistent attack type names:

| Type | Description | Use For |
|------|-------------|---------|
| `connection` | Initial connection | Port scans, probing |
| `scan` | Service enumeration | Banner grabs, version checks |
| `brute_force` | Credential guessing | Login attempts |
| `authentication_failure` | Failed login | Bad credentials |
| `authentication_success` | Successful login | Valid credentials |
| `command_execution` | Command run | Shell commands |
| `exploit` | Vulnerability exploit | CVE attempts |
| `data_exfiltration` | Data theft attempt | File downloads |
| `malware_upload` | Malware delivery | File uploads |

### Logging Best Practices

```python
# Log connection immediately
await log_attack(source_ip, source_port, "connection")

# Log each credential attempt
await log_attack(
    source_ip, source_port,
    "brute_force",
    credentials={"username": user, "password": pwd}
)

# Log successful authentication
await log_attack(
    source_ip, source_port,
    "authentication_success",
    credentials={"username": user, "password": pwd}
)

# Log commands executed
await log_attack(
    source_ip, source_port,
    "command_execution",
    command=cmd
)
```

---

## Testing Your Honeypot

### Local Testing

```powershell
# Set environment variables
$env:HONEYPOT_API_URL = "http://localhost:8000"
$env:HONEYPOT_EXTERNAL_PORT = "1234"

# Run directly
cd honeypots/your_type
python honeypot.py

# Test connection (another terminal)
telnet localhost 1234
# or
nc localhost 1234
```

### Docker Testing

```powershell
# Build
docker build -t honeypot-your-type:latest .

# Run with API connection
docker run -it --rm \
    -p 1234:1234 \
    -e HONEYPOT_API_URL=http://host.docker.internal:8000 \
    -e HONEYPOT_EXTERNAL_PORT=1234 \
    honeypot-your-type:latest
```

### Integration Testing

```powershell
# Start the full stack
docker-compose up -d

# Create honeypot via API
curl -X POST "http://localhost:8000/api/honeypots" \
    -H "Content-Type: application/json" \
    -d '{"name": "Test Honeypot", "type": "your_type", "port": 1234}'

# Send test attack
# (connect to port 1234 and interact)

# Check attack was logged
curl "http://localhost:8000/api/attacks?page_size=5"
```

### Unit Tests

Create `backend/tests/test_services/test_your_type_honeypot.py`:

```python
import pytest
from unittest.mock import patch, AsyncMock

@pytest.mark.asyncio
async def test_honeypot_logs_attack():
    """Test that honeypot logs attacks to API."""
    with patch('httpx.AsyncClient.post', new_callable=AsyncMock) as mock_post:
        mock_post.return_value.status_code = 201
        
        # Import and call your log function
        from honeypots.your_type.honeypot import log_attack
        
        await log_attack(
            source_ip="192.168.1.1",
            source_port=54321,
            attack_type="test"
        )
        
        mock_post.assert_called_once()
        call_data = mock_post.call_args[1]['json']
        assert call_data['source_ip'] == "192.168.1.1"
```

---

## Best Practices

### 1. Be Realistic

Make your honeypot convincing:

```python
# Good: Realistic banner
writer.write(b"SSH-2.0-OpenSSH_7.4p1 Debian-10+deb9u7\r\n")

# Bad: Obviously fake
writer.write(b"Welcome to Honeypot v1.0\r\n")
```

### 2. Handle Errors Gracefully

```python
async def handle_client(reader, writer):
    try:
        # Handle connection
        pass
    except ConnectionResetError:
        logger.debug("Connection reset by peer")
    except asyncio.TimeoutError:
        logger.debug("Connection timed out")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
    finally:
        try:
            writer.close()
            await writer.wait_closed()
        except:
            pass
```

### 3. Limit Resource Usage

```python
# Limit payload size
payload = data[:1000]

# Set connection timeouts
data = await asyncio.wait_for(reader.read(1024), timeout=30.0)

# Limit concurrent connections (in main)
server = await asyncio.start_server(
    handle_client,
    host='0.0.0.0',
    port=PORT,
    limit=100  # Max concurrent connections
)
```

### 4. Log Appropriately

```python
# INFO: Important events
logger.info(f"Connection from {source_ip}")
logger.info(f"Authentication attempt: {username}")

# DEBUG: Verbose details
logger.debug(f"Received data: {data[:100]}")

# WARNING: Suspicious activity
logger.warning(f"Potential exploit attempt from {source_ip}")

# ERROR: Problems
logger.error(f"Failed to log attack: {e}")
```

### 5. Support Configuration

```python
# Make behavior configurable
BANNER = os.getenv("HONEYPOT_BANNER", "Default Banner")
TIMEOUT = int(os.getenv("HONEYPOT_TIMEOUT", "60"))
DELAY_RESPONSE = float(os.getenv("HONEYPOT_DELAY", "0.5"))
```

### 6. Dockerfile Best Practices

```dockerfile
# Use slim base image
FROM python:3.10-slim

# Don't run as root
RUN useradd -m honeypot
USER honeypot

# Copy only what's needed
COPY --chown=honeypot:honeypot requirements.txt honeypot.py ./

# Use specific versions in requirements.txt
# httpx==0.24.1
# asyncio-mqtt==0.16.2
```

---

## Example Implementations

### SSH Honeypot (Paramiko)

See [honeypots/ssh/honeypot.py](../honeypots/ssh/honeypot.py)

Key features:
- RSA key generation
- Password authentication capture
- Command execution logging

### HTTP Honeypot (Flask)

See [honeypots/http_camera/app.py](../honeypots/http_camera/app.py)

Key features:
- Realistic web interface
- Form submission capture
- URL path logging

### MQTT Honeypot

See [honeypots/mqtt/honeypot.py](../honeypots/mqtt/honeypot.py)

Key features:
- MQTT protocol handling
- Topic subscription capture
- Message payload logging

---

## Troubleshooting

### Honeypot Won't Start

```bash
# Check container logs
docker logs honeypot_your_type

# Verify port isn't in use
netstat -tulpn | grep 1234

# Test Python script directly
python honeypot.py
```

### Attacks Not Being Logged

```bash
# Check API connectivity from container
docker exec honeypot_your_type curl http://host.docker.internal:8000/

# Verify environment variables
docker exec honeypot_your_type env | grep HONEYPOT

# Check backend logs
docker logs honeypot_backend | grep "attacks/log"
```

### Container Can't Reach API

```yaml
# docker-compose.yml - Add extra_hosts
services:
  your_honeypot:
    extra_hosts:
      - "host.docker.internal:host-gateway"
```

---

## Contributing

1. Follow the template structure
2. Add comprehensive logging
3. Include Dockerfile and requirements.txt
4. Update all backend configuration files
5. Add tests for your honeypot
6. Update documentation
