#!/usr/bin/env python3
"""
FTP Honeypot - Simulates a vulnerable FTP server.
Captures login attempts and file operations.
"""
import asyncio
import logging
import os
from datetime import datetime
import httpx

# Configuration from environment
HONEYPOT_ID = os.getenv("HONEYPOT_ID", "unknown")
HONEYPOT_NAME = os.getenv("HONEYPOT_NAME", "FTP Honeypot")
HONEYPOT_PORT = int(os.getenv("HONEYPOT_PORT", "2121"))
HONEYPOT_EXTERNAL_PORT = int(os.getenv("HONEYPOT_EXTERNAL_PORT", os.getenv("HONEYPOT_PORT", "2121")))
API_URL = os.getenv("API_URL", "http://backend:8000")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Fake credentials
VALID_CREDS = {
    ("admin", "admin"), ("root", "root"), ("ftp", "ftp"),
    ("anonymous", ""), ("user", "password"), ("admin", "1234"),
}

# Fake directory structure
FAKE_FILES = {
    "/": ["config", "backup", "firmware", "logs"],
    "/config": ["device.conf", "network.conf", "users.db"],
    "/backup": ["backup_2023.tar.gz", "config_old.zip"],
    "/firmware": ["firmware_v2.3.bin", "update.sh"],
    "/logs": ["access.log", "error.log", "system.log"],
}

# Setup logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def log_attack(source_ip: str, source_port: int, attack_type: str,
                     credentials: dict = None, payload: str = None, command: str = None):
    """Send attack log to API."""
    try:
        data = {
            "honeypot_port": HONEYPOT_EXTERNAL_PORT,
            "source_ip": source_ip,
            "source_port": source_port,
            "attack_type": attack_type,
            "protocol": "ftp",
            "credentials": credentials,
            "payload": payload,
            "command": command
        }
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(f"{API_URL}/api/attacks/log", json=data)
    except Exception as e:
        logger.error(f"Error logging attack: {e}")


class FTPSession:
    """Handles a single FTP client session."""
    
    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        self.reader = reader
        self.writer = writer
        self.client_ip, self.client_port = writer.get_extra_info("peername")
        self.authenticated = False
        self.username = None
        self.cwd = "/"
    
    async def send(self, message: str):
        """Send FTP response."""
        self.writer.write(f"{message}\r\n".encode())
        await self.writer.drain()
    
    async def handle(self):
        """Handle the FTP session."""
        logger.info(f"New FTP connection from {self.client_ip}:{self.client_port}")
        
        # Send banner
        await self.send("220 IoT-Device FTP Server v1.2.3 Ready")
        
        try:
            while True:
                data = await asyncio.wait_for(self.reader.readline(), timeout=120)
                if not data:
                    break
                
                line = data.decode('utf-8', errors='replace').strip()
                if not line:
                    continue
                
                parts = line.split(' ', 1)
                cmd = parts[0].upper()
                arg = parts[1] if len(parts) > 1 else ""
                
                await self._handle_command(cmd, arg)
                
        except asyncio.TimeoutError:
            pass
        except Exception as e:
            logger.debug(f"Session error: {e}")
        finally:
            self.writer.close()
    
    async def _handle_command(self, cmd: str, arg: str):
        """Handle FTP commands."""
        if cmd == "USER":
            self.username = arg
            await self.send("331 Password required")
        
        elif cmd == "PASS":
            creds = {"username": self.username, "password": arg}
            logger.info(f"FTP login attempt: {self.username}:{arg} from {self.client_ip}")
            
            if (self.username, arg) in VALID_CREDS or self.username == "anonymous":
                self.authenticated = True
                await self.send("230 Login successful")
                await log_attack(self.client_ip, self.client_port, "login_success", credentials=creds)
            else:
                await self.send("530 Login incorrect")
                await log_attack(self.client_ip, self.client_port, "login_attempt", credentials=creds)
        
        elif cmd == "PWD":
            await self.send(f'257 "{self.cwd}"')
        
        elif cmd == "CWD":
            path = arg if arg.startswith('/') else f"{self.cwd}/{arg}".replace('//', '/')
            if path in FAKE_FILES or path == "/":
                self.cwd = path
                await self.send("250 Directory changed")
            else:
                await self.send("550 Failed to change directory")
            await log_attack(self.client_ip, self.client_port, "command", command=f"CWD {arg}")
        
        elif cmd == "LIST" or cmd == "NLST":
            files = FAKE_FILES.get(self.cwd, [])
            await self.send("150 Opening data connection")
            await self.send("226 Transfer complete")
            await log_attack(self.client_ip, self.client_port, "command", command=f"LIST {self.cwd}")
        
        elif cmd == "RETR":
            await self.send("550 Permission denied")
            await log_attack(self.client_ip, self.client_port, "file_download", command=f"RETR {arg}")
        
        elif cmd == "STOR":
            await self.send("550 Permission denied")
            await log_attack(self.client_ip, self.client_port, "file_upload", command=f"STOR {arg}")
        
        elif cmd == "QUIT":
            await self.send("221 Goodbye")
        
        elif cmd == "SYST":
            await self.send("215 UNIX Type: L8")
        
        elif cmd == "TYPE":
            await self.send("200 Type set")
        
        elif cmd == "PASV":
            await self.send("227 Entering Passive Mode (127,0,0,1,0,0)")
        
        else:
            await self.send("502 Command not implemented")
            await log_attack(self.client_ip, self.client_port, "command", command=f"{cmd} {arg}")


async def handle_connection(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    """Handle incoming FTP connection."""
    session = FTPSession(reader, writer)
    await session.handle()


async def main():
    """Start the FTP honeypot server."""
    logger.info(f"Starting FTP Honeypot: {HONEYPOT_NAME}")
    logger.info(f"Listening on port {HONEYPOT_PORT}")
    logger.info(f"API URL: {API_URL}")

    server = await asyncio.start_server(handle_connection, "0.0.0.0", HONEYPOT_PORT)

    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("FTP Honeypot shutting down...")

