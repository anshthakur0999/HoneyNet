#!/usr/bin/env python3
"""
Elasticsearch Honeypot - Simulates an Elasticsearch server.
Captures API requests, query attempts, and data access.
"""
import logging
import os
import json
from datetime import datetime
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import httpx

# Configuration
HONEYPOT_ID = os.getenv("HONEYPOT_ID", "unknown")
HONEYPOT_NAME = os.getenv("HONEYPOT_NAME", "Elasticsearch Honeypot")
HONEYPOT_PORT = int(os.getenv("HONEYPOT_PORT", "9200"))
HONEYPOT_EXTERNAL_PORT = int(os.getenv("HONEYPOT_EXTERNAL_PORT", os.getenv("HONEYPOT_PORT", "9200")))
API_URL = os.getenv("API_URL", "http://backend:8000")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

logging.basicConfig(level=getattr(logging, LOG_LEVEL), format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="Elasticsearch", docs_url=None, redoc_url=None)

# Fake cluster info
CLUSTER_INFO = {
    "name": "production-cluster",
    "cluster_name": "elasticsearch",
    "cluster_uuid": "abc123-def456",
    "version": {
        "number": "7.17.0",
        "build_flavor": "default",
        "build_type": "docker",
        "build_hash": "bee86328705acaa9a6daede7140defd4d9ec56bd",
        "build_date": "2023-01-01T00:00:00.000Z",
        "lucene_version": "8.11.1",
        "minimum_wire_compatibility_version": "6.8.0",
        "minimum_index_compatibility_version": "6.0.0-beta1"
    },
    "tagline": "You Know, for Search"
}

FAKE_INDICES = ["users", "customers", "orders", "payments", "logs", "secrets"]

FAKE_DOCS = {
    "users": [
        {"_id": "1", "_source": {"username": "admin", "email": "admin@company.com", "role": "admin"}},
        {"_id": "2", "_source": {"username": "john", "email": "john@company.com", "password_hash": "5f4dcc3b5aa765d61d8327deb882cf99"}},
    ],
    "secrets": [
        {"_id": "1", "_source": {"name": "api_key", "value": "sk_live_xxxx"}},
        {"_id": "2", "_source": {"name": "db_password", "value": "super_secret_123"}},
    ]
}


async def log_attack(request: Request, attack_type: str, path: str = None, payload: str = None):
    """Log attack to API."""
    try:
        client_ip = request.headers.get("X-Forwarded-For", request.client.host).split(",")[0].strip()
        data = {
            "honeypot_port": HONEYPOT_EXTERNAL_PORT,
            "source_ip": client_ip,
            "source_port": 0,
            "attack_type": attack_type,
            "protocol": "http",
            "path": path,
            "payload": payload,
            "user_agent": request.headers.get("User-Agent", "")
        }
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(f"{API_URL}/api/attacks/log", json=data)
    except Exception as e:
        logger.error(f"Error logging attack: {e}")


@app.get("/")
async def root(request: Request):
    await log_attack(request, "reconnaissance", path="/")
    return JSONResponse(CLUSTER_INFO)


@app.get("/_cluster/health")
async def cluster_health(request: Request):
    await log_attack(request, "reconnaissance", path="/_cluster/health")
    return JSONResponse({
        "cluster_name": "elasticsearch",
        "status": "green",
        "timed_out": False,
        "number_of_nodes": 3,
        "number_of_data_nodes": 3,
        "active_primary_shards": 15,
        "active_shards": 30,
        "relocating_shards": 0,
        "initializing_shards": 0,
        "unassigned_shards": 0
    })


@app.get("/_cat/indices")
async def cat_indices(request: Request):
    await log_attack(request, "index_enumeration", path="/_cat/indices")
    lines = [f"green open {idx} abc123 1 1 1000 0 1mb 500kb" for idx in FAKE_INDICES]
    return JSONResponse({"indices": FAKE_INDICES})


@app.get("/_all/_search")
@app.post("/_all/_search")
@app.get("/_search")
@app.post("/_search")
async def search_all(request: Request):
    body = ""
    try:
        body = await request.body()
        body = body.decode('utf-8', errors='replace')
    except:
        pass
    await log_attack(request, "data_exfil", path=str(request.url.path), payload=body[:500])
    
    all_docs = []
    for docs in FAKE_DOCS.values():
        all_docs.extend(docs)
    
    return JSONResponse({
        "took": 5,
        "timed_out": False,
        "hits": {
            "total": {"value": len(all_docs), "relation": "eq"},
            "max_score": 1.0,
            "hits": all_docs[:10]
        }
    })


@app.get("/{index}/_search")
@app.post("/{index}/_search")
async def search_index(request: Request, index: str):
    body = ""
    try:
        body = await request.body()
        body = body.decode('utf-8', errors='replace')
    except:
        pass
    await log_attack(request, "index_access", path=f"/{index}/_search", payload=body[:500])
    
    docs = FAKE_DOCS.get(index, [])
    return JSONResponse({
        "took": 3,
        "hits": {"total": {"value": len(docs)}, "hits": docs}
    })


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def catch_all(request: Request, path: str):
    body = ""
    try:
        body = await request.body()
        body = body.decode('utf-8', errors='replace')[:500]
    except:
        pass
    await log_attack(request, "api_access", path=f"/{path}", payload=body)
    return JSONResponse({"acknowledged": True})


if __name__ == "__main__":
    import uvicorn
    logger.info(f"Starting Elasticsearch Honeypot: {HONEYPOT_NAME}")
    uvicorn.run(app, host="0.0.0.0", port=HONEYPOT_PORT)

