#!/usr/bin/env python3
"""
HTTP Router Honeypot - Simulates a router admin panel.
Captures login attempts and configuration changes.
"""
import logging
import os
import secrets
from datetime import datetime
from fastapi import FastAPI, Request, Form, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import httpx

# Configuration
HONEYPOT_ID = os.getenv("HONEYPOT_ID", "unknown")
HONEYPOT_NAME = os.getenv("HONEYPOT_NAME", "Router Honeypot")
HONEYPOT_PORT = int(os.getenv("HONEYPOT_PORT", "8081"))
HONEYPOT_EXTERNAL_PORT = int(os.getenv("HONEYPOT_EXTERNAL_PORT", os.getenv("HONEYPOT_PORT", "8081")))
API_URL = os.getenv("API_URL", "http://backend:8000")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

ROUTER_MODEL = os.getenv("ROUTER_MODEL", "NetGear R6700")
ROUTER_FIRMWARE = os.getenv("ROUTER_FIRMWARE", "V1.0.4.120_10.0.91")

FAKE_CREDENTIALS = {
    ("admin", "admin"), ("admin", "password"), ("admin", "1234"),
    ("root", "root"), ("user", "user"), ("admin", ""),
}

logging.basicConfig(level=getattr(logging, LOG_LEVEL), format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="Router Admin", docs_url=None, redoc_url=None)
os.makedirs("templates", exist_ok=True)
os.makedirs("static", exist_ok=True)
templates = Jinja2Templates(directory="templates")
sessions = {}


async def log_attack(request: Request, attack_type: str, credentials: dict = None, 
                     path: str = None, payload: str = None):
    """Log attack to API."""
    try:
        client_ip = request.headers.get("X-Forwarded-For", request.client.host).split(",")[0].strip()
        data = {
            "honeypot_port": HONEYPOT_EXTERNAL_PORT,
            "source_ip": client_ip,
            "source_port": 0,
            "attack_type": attack_type,
            "protocol": "http",
            "credentials": credentials,
            "path": path,
            "payload": payload,
            "user_agent": request.headers.get("User-Agent", "")
        }
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(f"{API_URL}/api/attacks/log", json=data)
    except Exception as e:
        logger.error(f"Error logging attack: {e}")


LOGIN_PAGE = """<!DOCTYPE html>
<html>
<head>
    <title>{model} - Login</title>
    <style>
        body {{ font-family: Arial; background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); 
               min-height: 100vh; display: flex; align-items: center; justify-content: center; margin: 0; }}
        .login-box {{ background: #fff; padding: 40px; border-radius: 10px; box-shadow: 0 10px 40px rgba(0,0,0,0.3);
                     width: 360px; }}
        .logo {{ text-align: center; margin-bottom: 20px; }}
        .logo h1 {{ color: #333; font-size: 24px; margin: 0; }}
        .logo p {{ color: #666; font-size: 12px; }}
        input {{ width: 100%; padding: 12px; margin: 10px 0; border: 1px solid #ddd; border-radius: 5px; box-sizing: border-box; }}
        button {{ width: 100%; padding: 12px; background: #4CAF50; color: white; border: none; 
                 border-radius: 5px; cursor: pointer; font-size: 16px; }}
        button:hover {{ background: #45a049; }}
        .error {{ color: red; text-align: center; margin-top: 10px; }}
        .footer {{ text-align: center; margin-top: 20px; color: #999; font-size: 11px; }}
    </style>
</head>
<body>
    <div class="login-box">
        <div class="logo">
            <h1>🌐 {model}</h1>
            <p>Router Administration</p>
        </div>
        <form method="post" action="/login">
            <input type="text" name="username" placeholder="Username" value="admin" required>
            <input type="password" name="password" placeholder="Password" required>
            <button type="submit">Login</button>
            {error}
        </form>
        <div class="footer">Firmware: {firmware}</div>
    </div>
</body>
</html>"""

DASHBOARD_PAGE = """<!DOCTYPE html>
<html>
<head>
    <title>{model} - Dashboard</title>
    <style>
        body {{ font-family: Arial; background: #f5f5f5; margin: 0; }}
        .header {{ background: #333; color: white; padding: 15px 20px; display: flex; justify-content: space-between; }}
        .nav {{ background: #444; padding: 10px 20px; }}
        .nav a {{ color: #ddd; text-decoration: none; margin-right: 20px; }}
        .content {{ padding: 20px; }}
        .card {{ background: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }}
        .status {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; }}
        .stat {{ text-align: center; }}
        .stat h3 {{ margin: 0; color: #333; font-size: 28px; }}
        .stat p {{ margin: 5px 0 0; color: #666; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ padding: 10px; text-align: left; border-bottom: 1px solid #eee; }}
        .online {{ color: green; }}
    </style>
</head>
<body>
    <div class="header">
        <h2>🌐 {model}</h2>
        <a href="/logout" style="color: white;">Logout</a>
    </div>
    <div class="nav">
        <a href="/dashboard">Status</a>
        <a href="/wireless">Wireless</a>
        <a href="/security">Security</a>
        <a href="/admin">Administration</a>
    </div>
    <div class="content">
        <div class="card">
            <h3>System Status</h3>
            <div class="status">
                <div class="stat"><h3 class="online">●</h3><p>Internet</p></div>
                <div class="stat"><h3>12</h3><p>Connected Devices</p></div>
                <div class="stat"><h3>45 Mbps</h3><p>Download Speed</p></div>
                <div class="stat"><h3>99.9%</h3><p>Uptime</p></div>
            </div>
        </div>
        <div class="card">
            <h3>Connected Devices</h3>
            <table>
                <tr><th>Device</th><th>IP Address</th><th>MAC</th><th>Status</th></tr>
                <tr><td>iPhone-John</td><td>192.168.1.101</td><td>AA:BB:CC:11:22:33</td><td class="online">Online</td></tr>
                <tr><td>Smart-TV</td><td>192.168.1.102</td><td>DD:EE:FF:44:55:66</td><td class="online">Online</td></tr>
                <tr><td>Laptop-Work</td><td>192.168.1.103</td><td>11:22:33:AA:BB:CC</td><td class="online">Online</td></tr>
            </table>
        </div>
    </div>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    await log_attack(request, "page_access", path="/")
    return HTMLResponse(LOGIN_PAGE.format(model=ROUTER_MODEL, firmware=ROUTER_FIRMWARE, error=""))


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return HTMLResponse(LOGIN_PAGE.format(model=ROUTER_MODEL, firmware=ROUTER_FIRMWARE, error=""))


@app.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    creds = {"username": username, "password": password}
    logger.info(f"Router login attempt: {username}:{password}")

    if (username, password) in FAKE_CREDENTIALS:
        session_id = secrets.token_hex(16)
        sessions[session_id] = {"username": username, "login_time": datetime.utcnow()}
        await log_attack(request, "login_success", credentials=creds, path="/login")
        response = RedirectResponse(url="/dashboard", status_code=303)
        response.set_cookie(key="session", value=session_id)
        return response
    else:
        await log_attack(request, "login_attempt", credentials=creds, path="/login")
        return HTMLResponse(
            LOGIN_PAGE.format(model=ROUTER_MODEL, firmware=ROUTER_FIRMWARE,
                            error='<p class="error">Invalid username or password</p>'),
            status_code=401
        )


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    session_id = request.cookies.get("session")
    if session_id not in sessions:
        return RedirectResponse(url="/login")
    await log_attack(request, "page_access", path="/dashboard")
    return HTMLResponse(DASHBOARD_PAGE.format(model=ROUTER_MODEL))


@app.get("/logout")
async def logout(request: Request):
    session_id = request.cookies.get("session")
    if session_id in sessions:
        del sessions[session_id]
    response = RedirectResponse(url="/login")
    response.delete_cookie(key="session")
    return response


@app.get("/{path:path}")
async def catch_all(request: Request, path: str):
    await log_attack(request, "path_traversal", path=f"/{path}")
    return HTMLResponse(LOGIN_PAGE.format(model=ROUTER_MODEL, firmware=ROUTER_FIRMWARE, error=""), status_code=404)


if __name__ == "__main__":
    import uvicorn
    logger.info(f"Starting Router Honeypot: {HONEYPOT_NAME}")
    logger.info(f"Listening on port {HONEYPOT_PORT}")
    uvicorn.run(app, host="0.0.0.0", port=HONEYPOT_PORT)

