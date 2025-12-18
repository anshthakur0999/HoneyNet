# IoT Honeypot Network - User Guide

This comprehensive guide covers everything you need to know to deploy, manage, and analyze honeypots using the IoT Honeypot Network platform.

## Table of Contents

1. [Getting Started](#getting-started)
2. [Dashboard Overview](#dashboard-overview)
3. [Managing Honeypots](#managing-honeypots)
4. [Viewing Attack Logs](#viewing-attack-logs)
5. [Analytics & Insights](#analytics--insights)
6. [Attack Simulation](#attack-simulation)
7. [Troubleshooting](#troubleshooting)

---

## Getting Started

### First-Time Setup

1. **Start the Infrastructure**
   ```powershell
   # From the project root directory
   .\start-project.ps1
   ```
   This starts PostgreSQL, Redis, the backend API, and the frontend.

2. **Build Honeypot Images** (first time only)
   ```powershell
   .\scripts\build-honeypots.ps1
   ```

3. **Access the Dashboard**
   - Open http://localhost:3000 in your browser
   - The API documentation is at http://localhost:8000/docs

### Stopping the Project

```powershell
.\stop-project.ps1
```

---

## Dashboard Overview

The dashboard (http://localhost:3000) provides a real-time overview of your honeypot network.

### Key Metrics

| Metric | Description |
|--------|-------------|
| **Active Honeypots** | Number of currently running honeypot containers |
| **Attacks Today** | Total attacks captured in the last 24 hours |
| **Unique Attackers** | Distinct IP addresses that have attacked |
| **Top Attack Type** | Most common attack type observed |

### Real-Time Feed

The live attack feed shows incoming attacks as they happen:
- **Source IP**: Attacker's IP address
- **Target**: Which honeypot was targeted
- **Type**: Classification of the attack
- **Time**: When the attack occurred

### Attack Trends Chart

The 24-hour chart shows attack patterns over time, helping identify:
- Peak attack hours
- Attack surges
- Quiet periods

---

## Managing Honeypots

### Honeypot Types

| Type | Description | Default Port | Protocol |
|------|-------------|--------------|----------|
| **Telnet** | Simulates vulnerable routers/IoT devices | 23 | TCP |
| **SSH** | Captures brute-force login attempts | 22 | TCP |
| **FTP** | Fake file server with credential logging | 21 | TCP |
| **HTTP Camera** | Fake IP camera web interface | 8080 | HTTP |
| **HTTP Router** | Fake router admin panel | 80 | HTTP |
| **MQTT** | IoT message broker honeypot | 1883 | TCP |
| **MySQL** | Database server honeypot | 3306 | TCP |
| **Redis** | In-memory database honeypot | 6379 | TCP |
| **Elasticsearch** | Search engine honeypot | 9200 | HTTP |

### Deploying a New Honeypot

1. Navigate to **Honeypots** page
2. Click **Deploy Honeypot** (purple button)
3. Fill in the form:
   - **Name**: A descriptive name (e.g., "Lab SSH Server")
   - **Type**: Select from the dropdown
   - **Port**: External port for attackers to connect (default provided)
4. Click **Deploy**

The honeypot will automatically start and begin capturing attacks.

### Managing Existing Honeypots

Each honeypot card shows:
- **Status**: Running (green) or Stopped (gray)
- **Port**: External port number
- **Attack Count**: Total attacks received
- **Container ID**: Docker container identifier

**Actions:**
- **Start**: Launch a stopped honeypot
- **Stop**: Gracefully stop a running honeypot
- **Delete**: Remove the honeypot (stops container first)

### Port Configuration

- Each honeypot needs a unique external port
- Standard ports (22, 23, 80) may require elevated privileges
- Recommended: Use high ports (2222, 2323, 8080) for testing
- Production: Map standard ports if needed

---

## Viewing Attack Logs

The Attack Logs page (http://localhost:3000/attacks) provides detailed information about captured attacks.

### Attack List

Each attack entry shows:
- **Time**: When the attack occurred
- **Source IP**: Attacker's IP address
- **Honeypot**: Target honeypot name and type
- **Attack Type**: Classification (brute_force, command_execution, etc.)
- **Protocol**: Network protocol used

### Filtering Attacks

Use the filter bar to narrow down results:

1. **By IP Address**: Enter partial or full IP
   - `192.168` matches all IPs starting with 192.168
   - `10.0.0.1` matches exact IP

2. Click **Filter** to apply

3. Click **Clear** to reset filters

### Pagination

- Navigate between pages using arrows
- 25 attacks per page
- Total count shown at bottom

### Exporting Data

1. Click **Export** button
2. CSV file downloads automatically
3. Contains all attacks (not just current page)
4. Fields: ID, Timestamp, Source IP, Honeypot, Type, Protocol, Credentials, Command, Country

### Attack Details

Click on any attack row to see:
- **Credentials**: Captured username/password combinations
- **Commands**: Shell commands executed by attacker
- **Payload**: Raw data sent
- **Geo Location**: Country and city (if available)

---

## Analytics & Insights

The Analytics page (http://localhost:3000/analytics) provides deeper insights into attacker behavior.

### Available Analytics

#### Attack Types Distribution
Pie chart showing breakdown of attack types:
- Brute Force
- Command Execution
- Exploit Attempts
- Port Scans
- Path Traversal

#### Attacks Over Time
Line chart showing attack frequency:
- Toggle between 7, 14, or 30 days
- Identify trends and patterns
- Spot anomalies

#### Top Targeted Honeypots
Bar chart showing which honeypots receive most attacks:
- Helps identify high-value targets
- Guides deployment strategy

#### Geographic Distribution
World map showing attack origins:
- Country breakdown
- City-level detail (when available)
- Identify threat regions

#### Common Credentials
Table of most frequently tried username/password combinations:
- Top usernames: admin, root, user, test
- Top passwords: admin, 123456, password, root
- Use for security awareness training

#### Attacker Profiles
Detailed profiles of repeat attackers:
- Total attacks
- Attack types used
- Honeypots targeted
- Threat score (0-100)

---

## Attack Simulation

For testing and demonstration, use the attack simulator:

```powershell
cd scripts
python simulate_attacks.py --intensity medium
```

### Intensity Levels

| Level | Attacks | Delay |
|-------|---------|-------|
| low | 5-10 per honeypot | 2-5 seconds |
| medium | 20-30 per honeypot | 0.5-2 seconds |
| high | 50-100 per honeypot | 0.1-0.5 seconds |

### What Gets Simulated

- SSH brute force attempts
- Telnet login attempts
- HTTP path scanning
- MQTT message injection
- MySQL/Redis connection attempts
- Various credential combinations

---

## Troubleshooting

### Common Issues

#### Honeypot Won't Start

**Symptom**: "Failed to start honeypot" error

**Solutions**:
1. Check if port is already in use:
   ```powershell
   netstat -ano | Select-String ":PORT"
   ```
2. Verify Docker image exists:
   ```powershell
   docker images | Select-String "honeypot"
   ```
3. Rebuild the image:
   ```powershell
   docker build -t honeypot-TYPE ./honeypots/TYPE
   ```

#### No Attacks Appearing

**Symptom**: Honeypot running but no attacks logged

**Solutions**:
1. Verify honeypot is actually receiving traffic
2. Check honeypot container logs:
   ```powershell
   docker logs honeypot-NAME
   ```
3. Ensure API is accessible from honeypot container
4. Run the attack simulator to test

#### Dashboard Not Loading

**Symptom**: Blank page or connection error

**Solutions**:
1. Verify frontend is running:
   ```powershell
   netstat -ano | Select-String ":3000"
   ```
2. Check for JavaScript errors in browser console
3. Restart the frontend:
   ```powershell
   cd frontend
   npm run dev
   ```

#### Database Connection Error

**Symptom**: Backend fails to start with database error

**Solutions**:
1. Verify PostgreSQL is running:
   ```powershell
   docker ps | Select-String "postgres"
   ```
2. Check database URL environment variable
3. Restart database:
   ```powershell
   docker-compose restart postgres
   ```

### Viewing Logs

**Backend Logs**: Shown in the terminal running uvicorn

**Frontend Logs**: Browser developer console (F12)

**Honeypot Logs**:
```powershell
docker logs -f CONTAINER_NAME
```

**Database Logs**:
```powershell
docker-compose logs -f postgres
```

### Getting Help

1. Check the API docs: http://localhost:8000/docs
2. Review test files for usage examples
3. Check GitHub issues for known problems

---

## Best Practices

### Security

1. **Network Isolation**: Run honeypots on isolated network segments
2. **Firewall Rules**: Block honeypot outbound connections to prevent abuse
3. **Regular Updates**: Keep honeypot images updated
4. **Access Control**: Protect dashboard access in production

### Deployment

1. **Unique Ports**: Never run two honeypots on the same port
2. **Descriptive Names**: Use clear names like "DMZ-SSH" or "Lab-Camera"
3. **Start Small**: Begin with 2-3 honeypots, expand based on capacity
4. **Monitor Resources**: Watch CPU/memory usage with many honeypots

### Analysis

1. **Daily Review**: Check dashboard daily for anomalies
2. **Export Regularly**: Backup attack logs periodically
3. **Track Trends**: Compare week-over-week attack patterns
4. **Profile Repeat Attackers**: Watch for persistent threats
