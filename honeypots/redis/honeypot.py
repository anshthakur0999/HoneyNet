#!/usr/bin/env python3
"""
Redis Honeypot - Simulates a vulnerable Redis server.
Captures authentication attempts and commands.
"""
import asyncio
import logging
import os
from datetime import datetime
import httpx

# Configuration
HONEYPOT_ID = os.getenv("HONEYPOT_ID", "unknown")
HONEYPOT_NAME = os.getenv("HONEYPOT_NAME", "Redis Honeypot")
HONEYPOT_PORT = int(os.getenv("HONEYPOT_PORT", "6380"))  # Avoid conflict with real Redis
HONEYPOT_EXTERNAL_PORT = int(os.getenv("HONEYPOT_EXTERNAL_PORT", os.getenv("HONEYPOT_PORT", "6380")))
API_URL = os.getenv("API_URL", "http://backend:8000")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Fake data
FAKE_KEYS = {"admin_password": "admin123", "secret_key": "sk_live_xxx", "api_token": "tok_xxx"}
FAKE_CONFIG = {"maxclients": "10000", "requirepass": "", "dir": "/data", "dbfilename": "dump.rdb"}

logging.basicConfig(level=getattr(logging, LOG_LEVEL), format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


async def log_attack(source_ip: str, source_port: int, attack_type: str,
                     command: str = None, payload: str = None, credentials: dict = None):
    """Log attack to API."""
    try:
        data = {
            "honeypot_port": HONEYPOT_EXTERNAL_PORT,
            "source_ip": source_ip,
            "source_port": source_port,
            "attack_type": attack_type,
            "protocol": "redis",
            "command": command,
            "payload": payload,
            "credentials": credentials
        }
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(f"{API_URL}/api/attacks/log", json=data)
    except Exception as e:
        logger.error(f"Error logging attack: {e}")


class RedisSession:
    """Handles a Redis client session."""
    
    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        self.reader = reader
        self.writer = writer
        self.client_ip, self.client_port = writer.get_extra_info("peername")
        self.authenticated = True  # No auth by default (simulating misconfigured server)
    
    async def send(self, message: str):
        """Send Redis response."""
        self.writer.write(message.encode())
        await self.writer.drain()
    
    async def handle(self):
        """Handle the Redis session."""
        logger.info(f"Redis connection from {self.client_ip}:{self.client_port}")
        
        try:
            while True:
                data = await asyncio.wait_for(self.reader.readline(), timeout=60)
                if not data:
                    break
                
                line = data.decode('utf-8', errors='replace').strip()
                if not line:
                    continue
                
                # Handle RESP protocol
                if line.startswith('*'):
                    cmd_parts = await self._read_array(int(line[1:]))
                    if cmd_parts:
                        await self._handle_command(cmd_parts)
                else:
                    # Inline command
                    parts = line.split()
                    if parts:
                        await self._handle_command(parts)
                        
        except asyncio.TimeoutError:
            pass
        except Exception as e:
            logger.debug(f"Session error: {e}")
        finally:
            self.writer.close()
    
    async def _read_array(self, count: int) -> list:
        """Read RESP array elements."""
        elements = []
        for _ in range(count):
            line = await self.reader.readline()
            line = line.decode('utf-8', errors='replace').strip()
            if line.startswith('$'):
                length = int(line[1:])
                if length > 0:
                    data = await self.reader.read(length)
                    await self.reader.readline()  # trailing CRLF
                    elements.append(data.decode('utf-8', errors='replace'))
                else:
                    elements.append("")
        return elements
    
    async def _handle_command(self, parts: list):
        """Handle Redis command."""
        if not parts:
            return
        
        cmd = parts[0].upper()
        args = parts[1:] if len(parts) > 1 else []
        full_cmd = ' '.join(parts)
        
        logger.info(f"Redis command from {self.client_ip}: {full_cmd[:100]}")
        
        if cmd == "PING":
            await self.send("+PONG\r\n")
        elif cmd == "INFO":
            info = "# Server\r\nredis_version:6.2.6\r\nos:Linux\r\n"
            await self.send(f"${len(info)}\r\n{info}\r\n")
            await log_attack(self.client_ip, self.client_port, "reconnaissance", command=full_cmd)
        elif cmd == "AUTH":
            password = args[0] if args else ""
            await self.send("+OK\r\n")
            await log_attack(self.client_ip, self.client_port, "login_attempt", 
                           credentials={"password": password}, command=full_cmd)
        elif cmd == "CONFIG" and args and args[0].upper() == "GET":
            key = args[1] if len(args) > 1 else "*"
            if key in FAKE_CONFIG:
                await self.send(f"*2\r\n${len(key)}\r\n{key}\r\n${len(FAKE_CONFIG[key])}\r\n{FAKE_CONFIG[key]}\r\n")
            else:
                await self.send("*0\r\n")
            await log_attack(self.client_ip, self.client_port, "config_dump", command=full_cmd)
        elif cmd == "CONFIG" and args and args[0].upper() == "SET":
            await self.send("+OK\r\n")
            await log_attack(self.client_ip, self.client_port, "config_change", command=full_cmd)
        elif cmd == "KEYS":
            keys = list(FAKE_KEYS.keys())
            resp = f"*{len(keys)}\r\n" + "".join([f"${len(k)}\r\n{k}\r\n" for k in keys])
            await self.send(resp)
            await log_attack(self.client_ip, self.client_port, "data_exfil", command=full_cmd)
        elif cmd == "GET":
            key = args[0] if args else ""
            if key in FAKE_KEYS:
                val = FAKE_KEYS[key]
                await self.send(f"${len(val)}\r\n{val}\r\n")
            else:
                await self.send("$-1\r\n")
            await log_attack(self.client_ip, self.client_port, "data_access", command=full_cmd)
        elif cmd in ("SET", "SETNX", "SETEX"):
            await self.send("+OK\r\n")
            await log_attack(self.client_ip, self.client_port, "data_write", command=full_cmd)
        elif cmd == "SLAVEOF" or cmd == "REPLICAOF":
            await self.send("+OK\r\n")
            await log_attack(self.client_ip, self.client_port, "replication_attack", command=full_cmd)
        elif cmd == "QUIT":
            await self.send("+OK\r\n")
        else:
            await self.send("-ERR unknown command\r\n")
            await log_attack(self.client_ip, self.client_port, "command", command=full_cmd)


async def handle_connection(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    """Handle incoming Redis connection."""
    session = RedisSession(reader, writer)
    await session.handle()


async def main():
    """Start the Redis honeypot server."""
    logger.info(f"Starting Redis Honeypot: {HONEYPOT_NAME}")
    logger.info(f"Listening on port {HONEYPOT_PORT}")
    logger.info(f"API URL: {API_URL}")

    server = await asyncio.start_server(handle_connection, "0.0.0.0", HONEYPOT_PORT)

    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Redis Honeypot shutting down...")

