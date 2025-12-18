#!/usr/bin/env python3
"""
HTTP Camera Honeypot - Simulates a vulnerable IP camera web interface.
Captures login attempts and exploitation attempts.
"""
import logging
import os
import base64
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, Request, Form, Response, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import httpx

# Configuration from environment
HONEYPOT_ID = os.getenv("HONEYPOT_ID", "unknown")
HONEYPOT_NAME = os.getenv("HONEYPOT_NAME", "IP Camera Honeypot")
HONEYPOT_PORT = int(os.getenv("HONEYPOT_PORT", "8080"))
# External port is what we report to the API (mapped from internal port)
HONEYPOT_EXTERNAL_PORT = int(os.getenv("HONEYPOT_EXTERNAL_PORT", os.getenv("HONEYPOT_PORT", "8080")))
API_URL = os.getenv("API_URL", "http://backend:8000")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Camera configuration
CAMERA_MODEL = os.getenv("HONEYPOT_MODEL", "HiCam Pro 2000")
CAMERA_FIRMWARE = os.getenv("HONEYPOT_FIRMWARE", "V2.3.1_20231015")

# Fake credentials
FAKE_CREDENTIALS = {
    ("admin", "admin"),
    ("admin", ""),
    ("admin", "12345"),
    ("admin", "password"),
    ("root", "root"),
}

# Setup logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="IP Camera",
    docs_url=None,
    redoc_url=None
)

# Create templates directory if not exists
os.makedirs("templates", exist_ok=True)
os.makedirs("static", exist_ok=True)

# Initialize templates
templates = Jinja2Templates(directory="templates")

# Session storage (simple in-memory)
sessions = {}


async def log_attack(
    request: Request,
    attack_type: str,
    credentials: dict = None,
    payload: str = None,
    raw_data: str = None
):
    """Send attack log to API."""
    try:
        client_ip = request.client.host if request.client else "unknown"
        client_port = request.client.port if request.client else 0
        
        data = {
            "honeypot_port": HONEYPOT_EXTERNAL_PORT,  # Use external port for API lookup
            "source_ip": client_ip,
            "source_port": client_port,
            "attack_type": attack_type,
            "protocol": "http",
            "credentials": credentials,
            "payload": payload,
            "raw_data": raw_data
        }
        
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(
                f"{API_URL}/api/attacks/log",
                json=data
            )
            
            if response.status_code != 201:
                logger.warning(f"Failed to log attack: {response.text}")
                
    except Exception as e:
        logger.error(f"Error logging attack: {e}")


# HTML Templates (embedded for simplicity)
LOGIN_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>IP Camera - Login</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            margin: 0;
            padding: 0;
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .login-container {
            background: #fff;
            padding: 40px;
            border-radius: 8px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.3);
            width: 350px;
        }
        .logo {
            text-align: center;
            margin-bottom: 30px;
        }
        .logo h1 {
            color: #333;
            font-size: 24px;
            margin: 0;
        }
        .logo p {
            color: #666;
            font-size: 12px;
            margin: 5px 0 0 0;
        }
        .form-group {
            margin-bottom: 20px;
        }
        .form-group label {
            display: block;
            margin-bottom: 8px;
            color: #333;
            font-weight: bold;
            font-size: 14px;
        }
        .form-group input {
            width: 100%;
            padding: 12px;
            border: 1px solid #ddd;
            border-radius: 4px;
            font-size: 14px;
            box-sizing: border-box;
        }
        .form-group input:focus {
            outline: none;
            border-color: #0066cc;
        }
        .btn {
            width: 100%;
            padding: 12px;
            background: #0066cc;
            color: white;
            border: none;
            border-radius: 4px;
            font-size: 16px;
            cursor: pointer;
            font-weight: bold;
        }
        .btn:hover {
            background: #0052a3;
        }
        .error {
            background: #fee;
            color: #c00;
            padding: 10px;
            border-radius: 4px;
            margin-bottom: 20px;
            font-size: 14px;
        }
        .footer {
            text-align: center;
            margin-top: 20px;
            color: #999;
            font-size: 11px;
        }
    </style>
</head>
<body>
    <div class="login-container">
        <div class="logo">
            <h1>{{ camera_model }}</h1>
            <p>Network Camera System</p>
        </div>
        {% if error %}
        <div class="error">{{ error }}</div>
        {% endif %}
        <form method="POST" action="/login">
            <div class="form-group">
                <label>Username</label>
                <input type="text" name="username" required autocomplete="off">
            </div>
            <div class="form-group">
                <label>Password</label>
                <input type="password" name="password" autocomplete="off">
            </div>
            <button type="submit" class="btn">Login</button>
        </form>
        <div class="footer">
            Firmware: {{ firmware }}<br>
            © 2023 HiCam Technologies
        </div>
    </div>
</body>
</html>
"""

DASHBOARD_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>IP Camera - Dashboard</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background: #1a1a2e;
            margin: 0;
            padding: 0;
            color: #fff;
        }
        .header {
            background: #16213e;
            padding: 15px 20px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid #2a2a4a;
        }
        .header h1 {
            margin: 0;
            font-size: 20px;
        }
        .header a {
            color: #fff;
            text-decoration: none;
            background: #c00;
            padding: 8px 16px;
            border-radius: 4px;
            font-size: 14px;
        }
        .container {
            display: flex;
            min-height: calc(100vh - 60px);
        }
        .sidebar {
            width: 200px;
            background: #16213e;
            padding: 20px;
        }
        .sidebar a {
            display: block;
            color: #aaa;
            text-decoration: none;
            padding: 10px;
            margin-bottom: 5px;
            border-radius: 4px;
        }
        .sidebar a:hover, .sidebar a.active {
            background: #2a2a4a;
            color: #fff;
        }
        .main {
            flex: 1;
            padding: 20px;
        }
        .camera-view {
            background: #000;
            width: 100%;
            max-width: 800px;
            aspect-ratio: 16/9;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 8px;
            color: #666;
            font-size: 18px;
        }
        .stats {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 20px;
            margin-top: 20px;
            max-width: 800px;
        }
        .stat-card {
            background: #16213e;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
        }
        .stat-card h3 {
            margin: 0 0 10px 0;
            font-size: 14px;
            color: #888;
        }
        .stat-card .value {
            font-size: 24px;
            font-weight: bold;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>{{ camera_model }} - Live View</h1>
        <a href="/logout">Logout</a>
    </div>
    <div class="container">
        <div class="sidebar">
            <a href="/dashboard" class="active">Live View</a>
            <a href="/playback">Playback</a>
            <a href="/settings">Settings</a>
            <a href="/network">Network</a>
            <a href="/system">System</a>
        </div>
        <div class="main">
            <div class="camera-view">
                📹 Camera Feed Loading...
            </div>
            <div class="stats">
                <div class="stat-card">
                    <h3>Status</h3>
                    <div class="value" style="color: #0f0;">Online</div>
                </div>
                <div class="stat-card">
                    <h3>Resolution</h3>
                    <div class="value">1080p</div>
                </div>
                <div class="stat-card">
                    <h3>Storage</h3>
                    <div class="value">45%</div>
                </div>
                <div class="stat-card">
                    <h3>Uptime</h3>
                    <div class="value">14d</div>
                </div>
            </div>
        </div>
    </div>
</body>
</html>
"""


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all HTTP requests."""
    client_ip = request.client.host if request.client else "unknown"
    
    # Log path scanning attempts
    suspicious_paths = [
        "/admin", "/cgi-bin", "/config", "/shell", "/cmd",
        "/.env", "/wp-admin", "/phpmyadmin", "/setup",
        "/HNAP1", "/sdk", "/onvif", "/login.cgi"
    ]
    
    path = request.url.path.lower()
    if any(susp in path for susp in suspicious_paths):
        await log_attack(
            request,
            attack_type="path_scan",
            payload=request.url.path
        )
        logger.info(f"Path scan from {client_ip}: {request.url.path}")
    
    response = await call_next(request)
    return response


@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Redirect to login page."""
    return RedirectResponse(url="/login")


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, error: str = None):
    """Show login page."""
    client_ip = request.client.host if request.client else "unknown"
    logger.info(f"Login page accessed from {client_ip}")
    
    # Log page access
    await log_attack(request, attack_type="page_access", payload="/login")
    
    html = LOGIN_PAGE.replace("{{ camera_model }}", CAMERA_MODEL)
    html = html.replace("{{ firmware }}", CAMERA_FIRMWARE)
    html = html.replace("{% if error %}", "" if error else "<!--")
    html = html.replace("{% endif %}", "" if error else "-->")
    html = html.replace("{{ error }}", error or "")
    
    return HTMLResponse(content=html)


@app.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(default="")):
    """Handle login attempt."""
    client_ip = request.client.host if request.client else "unknown"
    
    logger.info(f"Login attempt from {client_ip}: {username}:{password}")
    
    # Log the login attempt
    await log_attack(
        request,
        attack_type="http_login_attempt",
        credentials={"username": username, "password": password}
    )
    
    # Check credentials
    if (username, password) in FAKE_CREDENTIALS:
        # Create session
        import secrets
        session_id = secrets.token_hex(16)
        sessions[session_id] = {
            "username": username,
            "ip": client_ip,
            "created": datetime.utcnow()
        }
        
        response = RedirectResponse(url="/dashboard", status_code=303)
        response.set_cookie("session", session_id)
        return response
    
    # Failed login
    return RedirectResponse(url="/login?error=Invalid+credentials", status_code=303)


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Show dashboard (requires auth)."""
    session_id = request.cookies.get("session")
    
    if not session_id or session_id not in sessions:
        return RedirectResponse(url="/login")
    
    await log_attack(request, attack_type="dashboard_access", payload="/dashboard")
    
    html = DASHBOARD_PAGE.replace("{{ camera_model }}", CAMERA_MODEL)
    return HTMLResponse(content=html)


@app.get("/logout")
async def logout(request: Request):
    """Handle logout."""
    session_id = request.cookies.get("session")
    if session_id and session_id in sessions:
        del sessions[session_id]
    
    response = RedirectResponse(url="/login")
    response.delete_cookie("session")
    return response


@app.get("/settings", response_class=HTMLResponse)
@app.get("/network", response_class=HTMLResponse)
@app.get("/system", response_class=HTMLResponse)
@app.get("/playback", response_class=HTMLResponse)
async def protected_pages(request: Request):
    """Protected pages."""
    session_id = request.cookies.get("session")
    if not session_id or session_id not in sessions:
        return RedirectResponse(url="/login")
    
    await log_attack(request, attack_type="page_access", payload=request.url.path)
    
    return HTMLResponse(content=f"""
    <html>
    <head><title>IP Camera - {request.url.path}</title></head>
    <body style="background:#1a1a2e;color:#fff;font-family:Arial;">
        <h1>Page Under Construction</h1>
        <a href="/dashboard" style="color:#0066cc;">Back to Dashboard</a>
    </body>
    </html>
    """)


# Common vulnerability endpoints
@app.get("/cgi-bin/{path:path}")
@app.post("/cgi-bin/{path:path}")
async def cgi_bin(request: Request, path: str):
    """Log CGI-BIN access attempts (common exploit vector)."""
    await log_attack(
        request,
        attack_type="cgi_exploit_attempt",
        payload=f"/cgi-bin/{path}"
    )
    raise HTTPException(status_code=404)


@app.get("/HNAP1")
@app.get("/HNAP1/{path:path}")
async def hnap(request: Request, path: str = ""):
    """Log HNAP exploit attempts (D-Link vulnerabilities)."""
    await log_attack(
        request,
        attack_type="hnap_exploit_attempt",
        payload=f"/HNAP1/{path}"
    )
    raise HTTPException(status_code=404)


@app.get("/onvif/{path:path}")
async def onvif(request: Request, path: str):
    """Log ONVIF exploit attempts."""
    await log_attack(
        request,
        attack_type="onvif_exploit_attempt",
        payload=f"/onvif/{path}"
    )
    raise HTTPException(status_code=404)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=HONEYPOT_PORT)

