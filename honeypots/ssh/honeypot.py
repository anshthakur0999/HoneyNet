#!/usr/bin/env python3
"""
SSH Honeypot - Captures SSH brute force attempts.
Simulates a vulnerable SSH server to log credential attempts.
"""
import asyncio
import logging
import os
from datetime import datetime
from typing import Optional
import asyncssh
import httpx

# Configuration from environment
HONEYPOT_ID = os.getenv("HONEYPOT_ID", "unknown")
HONEYPOT_NAME = os.getenv("HONEYPOT_NAME", "SSH Honeypot")
HONEYPOT_PORT = int(os.getenv("HONEYPOT_PORT", "2222"))
# External port is what we report to the API (mapped from internal port)
HONEYPOT_EXTERNAL_PORT = int(os.getenv("HONEYPOT_EXTERNAL_PORT", os.getenv("HONEYPOT_PORT", "2222")))
API_URL = os.getenv("API_URL", "http://backend:8000")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Fake device configuration
DEVICE_HOSTNAME = os.getenv("HONEYPOT_HOSTNAME", "iot-device")
BANNER = "SSH-2.0-OpenSSH_7.4"

# Credentials that "work" (allow shell access for more data collection)
FAKE_CREDENTIALS = {
    ("admin", "admin"),
    ("root", "root"),
    ("root", "toor"),
    ("admin", "password"),
    ("admin", "1234"),
    ("pi", "raspberry"),
    ("ubnt", "ubnt"),
}

# Setup logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format="%(asctime)s - %(levelname)s - %(message)s"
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
    """Send attack log to API."""
    try:
        data = {
            "honeypot_port": HONEYPOT_EXTERNAL_PORT,  # Use external port for API lookup
            "source_ip": source_ip,
            "source_port": source_port,
            "attack_type": attack_type,
            "protocol": "ssh",
            "credentials": credentials,
            "command": command,
            "payload": payload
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


class SSHServer(asyncssh.SSHServer):
    """Custom SSH server for honeypot."""
    
    def __init__(self):
        self.client_ip = None
        self.client_port = None
        self.username = None
        self.password = None
    
    def connection_made(self, conn):
        """Called when a connection is made."""
        peername = conn.get_extra_info("peername")
        if peername:
            self.client_ip = peername[0]
            self.client_port = peername[1]
        logger.info(f"SSH connection from {self.client_ip}:{self.client_port}")
    
    def connection_lost(self, exc):
        """Called when connection is lost."""
        if exc:
            logger.debug(f"Connection lost: {exc}")
    
    def begin_auth(self, username):
        """Called when authentication begins."""
        self.username = username
        return True  # Allow authentication to proceed
    
    def password_auth_supported(self):
        """Enable password authentication."""
        return True
    
    async def validate_password(self, username, password):
        """Validate password (and log the attempt)."""
        self.username = username
        self.password = password
        
        logger.info(f"Auth attempt from {self.client_ip}: {username}:{password}")
        
        # Log the attempt
        await log_attack(
            source_ip=self.client_ip,
            source_port=self.client_port or 0,
            attack_type="ssh_login_attempt",
            credentials={"username": username, "password": password}
        )
        
        # Check if credentials are in our "vulnerable" list
        if (username, password) in FAKE_CREDENTIALS:
            logger.info(f"Successful login from {self.client_ip}: {username}")
            return True
        
        # Fail the authentication
        return False
    
    def public_key_auth_supported(self):
        """Disable public key auth to force password attempts."""
        return False


class SSHSession(asyncssh.SSHServerSession):
    """Handle SSH session after authentication."""
    
    def __init__(self, server: SSHServer):
        self.server = server
        self.channel = None
        self.commands = []
    
    def connection_made(self, channel):
        """Called when session channel is established."""
        self.channel = channel
    
    def shell_requested(self):
        """Called when shell is requested."""
        return True
    
    def exec_requested(self, command):
        """Called when command execution is requested."""
        asyncio.create_task(self._handle_command(command))
        return True
    
    async def _handle_command(self, command):
        """Handle an executed command."""
        logger.info(f"Command from {self.server.client_ip}: {command}")
        
        # Log the command
        await log_attack(
            source_ip=self.server.client_ip,
            source_port=self.server.client_port or 0,
            attack_type="command_execution",
            command=command
        )
        
        # Send fake response
        response = self._get_fake_response(command)
        if self.channel:
            self.channel.write(response + "\n")
            self.channel.close()
    
    def _get_fake_response(self, command: str) -> str:
        """Generate fake response for commands."""
        cmd = command.lower().strip()
        
        responses = {
            "id": "uid=0(root) gid=0(root) groups=0(root)",
            "whoami": "root",
            "uname -a": f"Linux {DEVICE_HOSTNAME} 4.14.151 #1 SMP mips GNU/Linux",
            "cat /etc/passwd": "root:x:0:0:root:/root:/bin/sh",
        }
        
        for key, value in responses.items():
            if cmd.startswith(key):
                return value
        
        return ""
    
    def pty_requested(self, term_type, term_size, term_modes):
        """Called when PTY is requested."""
        return True
    
    def data_received(self, data, datatype):
        """Called when data is received from client."""
        # Echo back for interactive shells
        if self.channel:
            self.channel.write(data)
    
    def eof_received(self):
        """Called when EOF is received."""
        if self.channel:
            self.channel.close()
        return False
    
    def break_received(self, msec):
        """Called on break."""
        return True


async def start_ssh_server():
    """Start the SSH honeypot server."""
    logger.info(f"Starting SSH Honeypot: {HONEYPOT_NAME}")
    logger.info(f"Listening on port {HONEYPOT_PORT}")
    
    # Generate or load host key
    try:
        host_key = asyncssh.generate_private_key("ssh-rsa", 2048)
    except Exception as e:
        logger.error(f"Failed to generate host key: {e}")
        return
    
    def server_factory():
        return SSHServer()
    
    def session_factory(server):
        return SSHSession(server)
    
    try:
        await asyncssh.create_server(
            server_factory,
            "",
            HONEYPOT_PORT,
            server_host_keys=[host_key],
            process_factory=None,
            session_factory=session_factory,
            login_timeout=120,
            server_version=BANNER
        )
        
        logger.info(f"SSH Honeypot listening on port {HONEYPOT_PORT}")
        
        # Keep running
        while True:
            await asyncio.sleep(3600)
            
    except Exception as e:
        logger.error(f"Failed to start SSH server: {e}")
        raise


async def main():
    """Main entry point."""
    await start_ssh_server()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("SSH Honeypot shutting down...")

