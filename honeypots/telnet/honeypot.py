#!/usr/bin/env python3
"""
Telnet Honeypot - Simulates a vulnerable IoT router/device.
Captures login attempts and commands from attackers.
"""
import asyncio
import logging
import os
import json
from datetime import datetime
from typing import Optional
import httpx

# Configuration from environment
HONEYPOT_ID = os.getenv("HONEYPOT_ID", "unknown")
HONEYPOT_NAME = os.getenv("HONEYPOT_NAME", "Telnet Honeypot")
HONEYPOT_PORT = int(os.getenv("HONEYPOT_PORT", "2323"))
# External port is what we report to the API (mapped from internal port)
HONEYPOT_EXTERNAL_PORT = int(os.getenv("HONEYPOT_EXTERNAL_PORT", os.getenv("HONEYPOT_PORT", "2323")))
API_URL = os.getenv("API_URL", "http://backend:8000")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Fake device configuration
DEVICE_BANNER = os.getenv("HONEYPOT_BANNER", "BusyBox v1.19.3 (2023-01-15 08:45:22 UTC) built-in shell (ash)")
DEVICE_HOSTNAME = os.getenv("HONEYPOT_HOSTNAME", "router")
FAKE_CREDENTIALS = {
    ("admin", "admin"): True,
    ("root", "root"): True,
    ("admin", "password"): True,
    ("admin", "1234"): True,
    ("root", ""): True,
    ("user", "user"): True,
}

# Setup logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class TelnetSession:
    """Handles a single telnet session with an attacker."""
    
    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        self.reader = reader
        self.writer = writer
        self.client_ip, self.client_port = writer.get_extra_info("peername")
        self.authenticated = False
        self.username = None
        self.commands_executed = []
        self.session_start = datetime.utcnow()
    
    async def send(self, message: str):
        """Send message to client."""
        self.writer.write(message.encode())
        await self.writer.drain()
    
    async def readline(self, timeout: float = 60.0) -> Optional[str]:
        """Read a line from client with timeout."""
        try:
            data = await asyncio.wait_for(
                self.reader.readline(),
                timeout=timeout
            )
            return data.decode("utf-8", errors="replace").strip()
        except asyncio.TimeoutError:
            return None
        except Exception as e:
            logger.error(f"Read error: {e}")
            return None
    
    async def handle_login(self) -> bool:
        """Handle login attempts."""
        max_attempts = 3
        
        for attempt in range(max_attempts):
            # Username prompt
            await self.send(f"\r\n{DEVICE_HOSTNAME} login: ")
            username = await self.readline()
            
            if username is None:
                return False
            
            # Password prompt
            await self.send("Password: ")
            password = await self.readline()
            
            if password is None:
                return False
            
            # Log the attempt
            await self.log_attack(
                attack_type="login_attempt",
                credentials={"username": username, "password": password}
            )
            
            logger.info(f"Login attempt from {self.client_ip}: {username}:{password}")
            
            # Check if credentials are in our "vulnerable" list
            if (username, password) in FAKE_CREDENTIALS:
                self.authenticated = True
                self.username = username
                await self.send("\r\n")
                return True
            else:
                await self.send("\r\nLogin incorrect\r\n")
        
        await self.send("\r\nMaximum login attempts exceeded.\r\n")
        return False
    
    async def handle_shell(self):
        """Handle shell commands after authentication."""
        # Send welcome banner
        await self.send(f"\r\n{DEVICE_BANNER}\r\n\r\n")
        
        while True:
            # Send prompt
            await self.send(f"{self.username}@{DEVICE_HOSTNAME}:~# ")
            
            # Read command
            command = await self.readline(timeout=300)  # 5 min timeout
            
            if command is None:
                break
            
            if not command:
                continue
            
            # Log command
            self.commands_executed.append(command)
            await self.log_attack(
                attack_type="command_execution",
                command=command
            )
            
            logger.info(f"Command from {self.client_ip}: {command}")
            
            # Handle common commands with fake responses
            response = self.get_fake_response(command)
            
            if response == "__EXIT__":
                await self.send("\r\nGoodbye.\r\n")
                break
            
            if response:
                await self.send(response + "\r\n")
    
    def get_fake_response(self, command: str) -> str:
        """Generate fake responses for common commands."""
        cmd_lower = command.lower().strip()
        parts = cmd_lower.split()
        
        if not parts:
            return ""
        
        base_cmd = parts[0]
        
        # Exit commands
        if base_cmd in ["exit", "logout", "quit"]:
            return "__EXIT__"
        
        # Common reconnaissance commands
        responses = {
            "id": "uid=0(root) gid=0(root) groups=0(root)",
            "whoami": "root",
            "pwd": "/root",
            "uname": "Linux",
            "uname -a": "Linux router 4.14.151 #1 SMP Thu Oct 24 11:22:33 UTC 2023 mips GNU/Linux",
            "cat /etc/passwd": "root:x:0:0:root:/root:/bin/ash\nnobody:x:65534:65534:nobody:/var:/bin/false\nadmin:x:1000:1000:admin:/home/admin:/bin/ash",
            "cat /proc/cpuinfo": "system type\t\t: MediaTek MT7621 ver:1 eco:3\nprocessor\t\t: 0\ncpu model\t\t: MIPS 1004Kc V2.15\nBogoMIPS\t\t: 583.68",
            "ls": "bin  etc  lib  mnt  proc  root  sbin  tmp  usr  var",
            "ls -la": "total 52\ndrwxr-xr-x   18 root root  4096 Jan 15 08:45 .\ndrwxr-xr-x   18 root root  4096 Jan 15 08:45 ..\ndrwxr-xr-x    2 root root  4096 Jan 15 08:45 bin\ndrwxr-xr-x    3 root root  4096 Jan 15 08:45 etc\ndrwxr-xr-x    4 root root  4096 Jan 15 08:45 lib",
            "ifconfig": "eth0      Link encap:Ethernet  HWaddr 00:11:22:33:44:55\n          inet addr:192.168.1.1  Bcast:192.168.1.255  Mask:255.255.255.0\n          UP BROADCAST RUNNING MULTICAST  MTU:1500  Metric:1",
            "ps": "  PID USER       VSZ STAT COMMAND\n    1 root      1548 S    init\n  123 root      1420 S    /usr/sbin/dropbear\n  456 root      1260 S    /usr/sbin/httpd",
            "cat /etc/shadow": "-ash: cat: /etc/shadow: Permission denied",
            "help": "Built-in commands:\n  cd exit help history jobs pwd\n",
        }
        
        # Check for exact matches first
        if cmd_lower in responses:
            return responses[cmd_lower]
        
        # Check base command matches
        if base_cmd in responses:
            return responses[base_cmd]
        
        # Handle wget/curl (common for malware download)
        if base_cmd in ["wget", "curl", "tftp"]:
            return f"-ash: {base_cmd}: not found"
        
        # Handle cd
        if base_cmd == "cd":
            return ""
        
        # Handle echo
        if base_cmd == "echo":
            return " ".join(parts[1:]) if len(parts) > 1 else ""
        
        # Handle cat for unknown files
        if base_cmd == "cat":
            if len(parts) > 1:
                return f"cat: {parts[1]}: No such file or directory"
            return ""
        
        # Default: command not found
        return f"-ash: {base_cmd}: not found"
    
    async def log_attack(
        self,
        attack_type: str,
        credentials: dict = None,
        command: str = None,
        payload: str = None
    ):
        """Send attack log to API."""
        try:
            data = {
                "honeypot_port": HONEYPOT_EXTERNAL_PORT,  # Use external port for API lookup
                "source_ip": self.client_ip,
                "source_port": self.client_port,
                "attack_type": attack_type,
                "protocol": "telnet",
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


async def handle_connection(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    """Handle incoming telnet connection."""
    session = TelnetSession(reader, writer)
    
    logger.info(f"New connection from {session.client_ip}:{session.client_port}")
    
    try:
        # Initial banner (mimics router telnet)
        await session.send(f"\r\n{DEVICE_HOSTNAME} login system\r\n")
        
        # Handle login
        if await session.handle_login():
            # Handle shell interaction
            await session.handle_shell()
        
        logger.info(
            f"Session ended: {session.client_ip} - "
            f"Auth: {session.authenticated} - "
            f"Commands: {len(session.commands_executed)}"
        )
        
    except Exception as e:
        logger.error(f"Session error: {e}")
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass


async def main():
    """Start the telnet honeypot server."""
    logger.info(f"Starting Telnet Honeypot: {HONEYPOT_NAME}")
    logger.info(f"Listening on port {HONEYPOT_PORT}")
    logger.info(f"API URL: {API_URL}")
    
    server = await asyncio.start_server(
        handle_connection,
        "0.0.0.0",
        HONEYPOT_PORT
    )
    
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Honeypot shutting down...")

