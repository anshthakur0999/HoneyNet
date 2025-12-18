# Honeypot Attack Demonstration Scripts

Individual attack demonstration scripts for each honeypot type.

## Quick Start

```powershell
# Run all demos
python run_all_demos.py

# Run specific honeypot demo
python run_all_demos.py --type ssh
python run_all_demos.py --type mysql
python run_all_demos.py --type redis

# Quick demo (fewer attacks)
python run_all_demos.py --quick

# List available demos
python run_all_demos.py --list
```

## Available Demos

| Script | Port | Description |
|--------|------|-------------|
| `demo_ssh.py` | 2222 | SSH brute force, Mirai-style attacks, post-exploitation |
| `demo_telnet.py` | 2323 | Mirai botnet credentials, IoT device defaults |
| `demo_http_camera.py` | 8080 | IP camera exploits, CVE attacks, video stream access |
| `demo_http_router.py` | 8081 | Router admin attacks, DNS hijacking, firmware exploits |
| `demo_mysql.py` | 3306 | SQL injection, data exfiltration, UDF exploits |
| `demo_redis.py` | 6379 | Unauthorized access, webshell upload, SSH key injection |
| `demo_elasticsearch.py` | 9200 | Index enumeration, RCE via scripts, ransomware |
| `demo_mqtt.py` | 1883 | IoT protocol attacks, topic hijacking, botnet C2 |
| `demo_ftp.py` | 21 | Anonymous access, brute force, bounce attacks |

## Individual Script Usage

Each demo script supports options:

```powershell
# SSH Demo
python demo_ssh.py --port 2222 --demo all      # Run all SSH demos
python demo_ssh.py --demo brute --count 20     # Just brute force, 20 attempts
python demo_ssh.py --demo exploit              # Post-exploitation only
python demo_ssh.py --demo botnet               # Botnet simulation

# MySQL Demo
python demo_mysql.py --demo sqli               # SQL injection only
python demo_mysql.py --demo exfil              # Data exfiltration
python demo_mysql.py --demo udf                # UDF privilege escalation

# Redis Demo
python demo_redis.py --demo webshell           # Webshell upload attack
python demo_redis.py --demo ssh                # SSH key injection
python demo_redis.py --demo replica            # Replication attack
```

## Demo Types per Script

### SSH (`demo_ssh.py`)
- `brute` - Credential brute force
- `exploit` - Post-exploitation commands
- `botnet` - Botnet spreading simulation

### Telnet (`demo_telnet.py`)
- `scan` - Mirai-style credential scan
- `infect` - Full infection chain
- `iot` - IoT device-specific attacks

### HTTP Camera (`demo_http_camera.py`)
- `login` - Admin login brute force
- `enum` - Path enumeration
- `cve` - Known CVE exploits
- `video` - Video stream access

### HTTP Router (`demo_http_router.py`)
- `discover` - Admin panel discovery
- `creds` - Default credential attacks
- `config` - Configuration theft
- `cve` - Router CVE exploits
- `dns` - DNS hijacking
- `cmd` - Command injection
- `firmware` - Malicious firmware upload

### MySQL (`demo_mysql.py`)
- `brute` - Credential brute force
- `sqli` - SQL injection attacks
- `exfil` - Data exfiltration
- `udf` - UDF privilege escalation

### Redis (`demo_redis.py`)
- `access` - Unauthorized access
- `theft` - Data extraction
- `webshell` - Webshell via CONFIG
- `ssh` - SSH key injection
- `replica` - Replication attack
- `lua` - Lua script RCE

### Elasticsearch (`demo_elasticsearch.py`)
- `enum` - Cluster enumeration
- `search` - Sensitive data search
- `exfil` - Bulk data export
- `rce` - Script injection RCE
- `cve` - Known CVE exploits
- `destruct` - Ransomware simulation

### MQTT (`demo_mqtt.py`)
- `scan` - Broker discovery
- `auth` - Authentication bypass
- `subscribe` - Topic eavesdropping
- `publish` - Malicious commands
- `botnet` - IoT botnet C2
- `dos` - DoS patterns

### FTP (`demo_ftp.py`)
- `anon` - Anonymous access
- `brute` - Credential brute force
- `traverse` - Path traversal
- `files` - Malicious file operations
- `exfil` - Data exfiltration
- `bounce` - FTP bounce attack

## Requirements

```
httpx
asyncio
```

These are already included in the main project requirements.
