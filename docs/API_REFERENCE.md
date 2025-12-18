# API Reference

Complete reference for the IoT Honeypot Network REST API.

**Base URL**: `http://localhost:8000`

**Interactive Docs**: http://localhost:8000/docs (Swagger UI)

---

## Authentication

Currently, the API does not require authentication. In production deployments, implement authentication middleware.

---

## Honeypots API

### List All Honeypots

```http
GET /api/honeypots
```

**Response** `200 OK`
```json
{
  "honeypots": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "SSH Honeypot",
      "type": "ssh",
      "port": 2222,
      "internal_port": 2222,
      "container_id": "abc123def456",
      "status": "running",
      "ip_address": "172.18.0.5",
      "config": {"banner": "SSH-2.0-OpenSSH_8.4"},
      "created_at": "2025-12-15T10:30:00Z",
      "updated_at": "2025-12-15T10:30:00Z",
      "attack_count": 150
    }
  ],
  "total": 1
}
```

### Get Honeypot by ID

```http
GET /api/honeypots/{id}
```

**Parameters**
| Name | Type | Description |
|------|------|-------------|
| id | UUID | Honeypot unique identifier |

**Response** `200 OK` - Single honeypot object

**Error** `404 Not Found` - Honeypot does not exist

### Create Honeypot

```http
POST /api/honeypots?auto_start=true
```

**Query Parameters**
| Name | Type | Default | Description |
|------|------|---------|-------------|
| auto_start | boolean | true | Start container immediately |

**Request Body**
```json
{
  "name": "My SSH Honeypot",
  "type": "ssh",
  "port": 2222,
  "config": {
    "banner": "SSH-2.0-OpenSSH_8.4"
  }
}
```

**Fields**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| name | string | Yes | Display name (1-255 chars) |
| type | string | Yes | Honeypot type (see below) |
| port | integer | Yes | External port (1-65535) |
| config | object | No | Type-specific configuration |

**Valid Types**
- `telnet`
- `ssh`
- `ftp`
- `http_camera`
- `http_router`
- `mqtt`
- `mysql`
- `redis`
- `elasticsearch`

**Response** `201 Created`
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "My SSH Honeypot",
  "type": "ssh",
  "port": 2222,
  "status": "running",
  ...
}
```

**Errors**
- `422 Unprocessable Entity` - Validation error

### Update Honeypot

```http
PATCH /api/honeypots/{id}
```

**Request Body** (all fields optional)
```json
{
  "name": "Updated Name",
  "config": {"timeout": 60}
}
```

**Response** `200 OK` - Updated honeypot object

### Delete Honeypot

```http
DELETE /api/honeypots/{id}
```

Stops the container (if running) and removes the honeypot record.

**Response** `200 OK`
```json
{
  "message": "Honeypot deleted successfully"
}
```

### Start Honeypot

```http
POST /api/honeypots/{id}/start
```

Starts the Docker container for a stopped honeypot.

**Response** `200 OK` - Updated honeypot with status "running"

**Errors**
- `400 Bad Request` - Already running or Docker error

### Stop Honeypot

```http
POST /api/honeypots/{id}/stop
```

Gracefully stops the honeypot container.

**Response** `200 OK` - Updated honeypot with status "stopped"

### Get Honeypot Logs

```http
GET /api/honeypots/{id}/logs?lines=100
```

**Query Parameters**
| Name | Type | Default | Description |
|------|------|---------|-------------|
| lines | integer | 100 | Number of log lines |

**Response** `200 OK`
```json
{
  "logs": "2025-12-15 10:30:00 Connection from 192.168.1.1\n..."
}
```

---

## Attacks API

### List Attacks

```http
GET /api/attacks
```

**Query Parameters**
| Name | Type | Description |
|------|------|-------------|
| page | integer | Page number (default: 1) |
| page_size | integer | Items per page (default: 50, max: 500) |
| honeypot_id | UUID | Filter by honeypot |
| source_ip | string | Filter by IP (partial match) |
| attack_type | string | Filter by type (partial match) |
| start_date | datetime | Filter from date |
| end_date | datetime | Filter to date |

**Response** `200 OK`
```json
{
  "attacks": [
    {
      "id": 1234,
      "honeypot_id": "550e8400-e29b-41d4-a716-446655440000",
      "honeypot_name": "SSH Honeypot",
      "honeypot_type": "ssh",
      "source_ip": "192.168.1.100",
      "source_port": 54321,
      "attack_type": "brute_force",
      "protocol": "ssh",
      "payload": null,
      "credentials": {
        "username": "admin",
        "password": "password123"
      },
      "command": "ls -la",
      "geo_location": {
        "country": "United States",
        "country_code": "US",
        "city": "New York",
        "lat": 40.7128,
        "lng": -74.0060
      },
      "timestamp": "2025-12-15T10:30:00Z"
    }
  ],
  "total": 1500,
  "page": 1,
  "page_size": 50
}
```

### Get Attack by ID

```http
GET /api/attacks/{id}
```

**Response** `200 OK` - Single attack object

**Error** `404 Not Found`

### Get Recent Attacks

```http
GET /api/attacks/recent?limit=20
```

Returns the most recent attacks for the live feed.

**Query Parameters**
| Name | Type | Default | Description |
|------|------|---------|-------------|
| limit | integer | 20 | Number of attacks |

**Response** `200 OK` - Array of attack objects

### Log Attack (Internal)

```http
POST /api/attacks/log
```

Used by honeypot containers to report attacks.

**Request Body**
```json
{
  "honeypot_port": 2222,
  "source_ip": "192.168.1.100",
  "source_port": 54321,
  "attack_type": "brute_force",
  "protocol": "ssh",
  "credentials": {
    "username": "admin",
    "password": "password123"
  },
  "command": "ls -la",
  "payload": "raw data"
}
```

**Fields**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| honeypot_port | integer | Yes | External port of target honeypot |
| source_ip | string | Yes | Attacker IP address |
| source_port | integer | No | Attacker source port |
| attack_type | string | Yes | Type classification |
| protocol | string | No | Network protocol |
| credentials | object | No | Username/password |
| command | string | No | Executed command |
| payload | string | No | Raw payload data |

**Response** `201 Created` - Created attack object

**Error** `404 Not Found` - No honeypot on specified port

### Get Attack Types

```http
GET /api/attacks/types/list
```

Returns list of unique attack types observed.

**Response** `200 OK`
```json
{
  "attack_types": ["brute_force", "command_execution", "exploit", "scan"]
}
```

### Delete All Attacks

```http
DELETE /api/attacks
```

⚠️ **Caution**: Permanently deletes all attack records.

**Response** `200 OK`
```json
{
  "message": "All attacks deleted"
}
```

---

## Attacker Profiles API

### List Attacker Profiles

```http
GET /api/attacks/attackers/profiles
```

**Query Parameters**
| Name | Type | Default | Description |
|------|------|---------|-------------|
| limit | integer | 50 | Number of profiles |
| sort_by | string | threat_score | Sort field |

**Response** `200 OK`
```json
[
  {
    "ip_address": "192.168.1.100",
    "total_attacks": 150,
    "unique_honeypots_targeted": 3,
    "first_seen": "2025-12-01T10:00:00Z",
    "last_seen": "2025-12-15T10:30:00Z",
    "threat_score": 85.5,
    "attack_types": ["brute_force", "command_execution"],
    "geo_location": {
      "country": "Russia",
      "city": "Moscow"
    }
  }
]
```

### Get Attacker by IP

```http
GET /api/attacks/attackers/{ip_address}
```

**Response** `200 OK` - Single attacker profile

**Error** `404 Not Found` - No attacks from this IP

---

## Analytics API

### Dashboard Summary

```http
GET /api/analytics/summary
```

**Response** `200 OK`
```json
{
  "active_honeypots": 5,
  "total_attacks_today": 250,
  "total_attacks_week": 1500,
  "total_attacks_all": 10000,
  "unique_attackers_today": 45,
  "unique_attackers_all": 500,
  "top_attack_types": [
    {"type": "brute_force", "count": 5000},
    {"type": "scan", "count": 3000}
  ],
  "top_targeted_honeypots": [
    {"name": "SSH Honeypot", "type": "ssh", "count": 4000}
  ],
  "attacks_by_hour": [
    {"hour": "00:00", "timestamp": "2025-12-15T00:00:00Z", "count": 50}
  ]
}
```

### Attacks Over Time

```http
GET /api/analytics/attacks-over-time?days=7
```

**Query Parameters**
| Name | Type | Default | Max | Description |
|------|------|---------|-----|-------------|
| days | integer | 7 | 90 | Number of days |

**Response** `200 OK`
```json
{
  "data": [
    {"date": "2025-12-08", "count": 200},
    {"date": "2025-12-09", "count": 250}
  ],
  "days": 7
}
```

### Attack Types Distribution

```http
GET /api/analytics/attack-types?days=30
```

**Response** `200 OK`
```json
{
  "data": [
    {"type": "brute_force", "count": 500},
    {"type": "command_execution", "count": 200}
  ],
  "days": 30
}
```

### Geographic Distribution

```http
GET /api/analytics/geo-distribution?days=30
```

**Response** `200 OK`
```json
{
  "data": [
    {
      "country": "United States",
      "country_code": "US",
      "count": 500,
      "percentage": 25.5
    }
  ],
  "days": 30
}
```

### Credentials Analysis

```http
GET /api/analytics/credentials-tried?limit=50
```

**Response** `200 OK`
```json
{
  "data": [
    {"username": "admin", "password": "admin", "count": 150},
    {"username": "root", "password": "root", "count": 120}
  ]
}
```

### Honeypot Activity

```http
GET /api/analytics/honeypot-activity?days=7
```

**Response** `200 OK`
```json
{
  "data": [
    {
      "honeypot_id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "SSH Honeypot",
      "type": "ssh",
      "attack_count": 500,
      "unique_attackers": 50
    }
  ],
  "days": 7
}
```

---

## WebSocket Events

Connect to `ws://localhost:8000/socket.io/` for real-time updates.

### Events

**`new_attack`** - Fired when a new attack is logged
```json
{
  "id": 1234,
  "source_ip": "192.168.1.100",
  "honeypot_name": "SSH Honeypot",
  "attack_type": "brute_force",
  "timestamp": "2025-12-15T10:30:00Z"
}
```

**`honeypot_status`** - Fired when honeypot status changes
```json
{
  "honeypot_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "running"
}
```

---

## Error Responses

All errors follow this format:

```json
{
  "detail": "Error message describing what went wrong"
}
```

### HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request - Invalid parameters |
| 404 | Not Found - Resource doesn't exist |
| 422 | Validation Error - Invalid request body |
| 500 | Internal Server Error |

### Validation Errors

```json
{
  "detail": [
    {
      "loc": ["body", "port"],
      "msg": "ensure this value is less than or equal to 65535",
      "type": "value_error.number.not_le"
    }
  ]
}
```

---

## Rate Limiting

Currently no rate limiting is implemented. For production:
- Consider adding rate limits to `/api/attacks/log`
- Protect analytics endpoints from abuse
