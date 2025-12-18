"""FastAPI application entry point."""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import socketio

from .config import get_settings
from .database import init_db
from .routers import honeypots, attacks, analytics

# Configure logging
settings = get_settings()
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Create Socket.IO server
sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins="*"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    logger.info("Starting IoT Honeypot Network Backend...")
    await init_db()
    logger.info("Database initialized")
    yield
    # Shutdown
    logger.info("Shutting down IoT Honeypot Network Backend...")


# Create FastAPI app
app = FastAPI(
    title="IoT Honeypot Network API",
    description="API for managing IoT honeypots and analyzing attacker behavior",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(honeypots.router, prefix="/api/honeypots", tags=["Honeypots"])
app.include_router(attacks.router, prefix="/api/attacks", tags=["Attacks"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])

# Create combined ASGI app with Socket.IO
socket_app = socketio.ASGIApp(sio, app)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "IoT Honeypot Network API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


# Socket.IO events
@sio.event
async def connect(sid, environ):
    """Handle client connection."""
    logger.info(f"Client connected: {sid}")
    await sio.emit("connected", {"message": "Connected to Honeypot Network"}, room=sid)


@sio.event
async def disconnect(sid):
    """Handle client disconnection."""
    logger.info(f"Client disconnected: {sid}")


@sio.event
async def subscribe_attacks(sid):
    """Subscribe to attack events."""
    await sio.enter_room(sid, "attacks")
    logger.info(f"Client {sid} subscribed to attacks")


@sio.event
async def unsubscribe_attacks(sid):
    """Unsubscribe from attack events."""
    await sio.leave_room(sid, "attacks")
    logger.info(f"Client {sid} unsubscribed from attacks")


# Export for external use
async def broadcast_attack(attack_data: dict):
    """Broadcast attack event to subscribed clients."""
    await sio.emit("attack", attack_data, room="attacks")


async def broadcast_honeypot_status(honeypot_id: str, status: str):
    """Broadcast honeypot status change."""
    await sio.emit("honeypot_status", {
        "honeypot_id": honeypot_id,
        "status": status
    })

