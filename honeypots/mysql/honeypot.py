#!/usr/bin/env python3
"""
MySQL Honeypot - Simulates a MySQL server.
Captures login attempts and SQL queries.
"""
import asyncio
import logging
import os
import struct
import hashlib
from datetime import datetime
import httpx

# Configuration
HONEYPOT_ID = os.getenv("HONEYPOT_ID", "unknown")
HONEYPOT_NAME = os.getenv("HONEYPOT_NAME", "MySQL Honeypot")
HONEYPOT_PORT = int(os.getenv("HONEYPOT_PORT", "3306"))
HONEYPOT_EXTERNAL_PORT = int(os.getenv("HONEYPOT_EXTERNAL_PORT", os.getenv("HONEYPOT_PORT", "3306")))
API_URL = os.getenv("API_URL", "http://backend:8000")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

VALID_CREDS = {("root", "root"), ("root", ""), ("admin", "admin"), ("mysql", "mysql")}

logging.basicConfig(level=getattr(logging, LOG_LEVEL), format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


async def log_attack(source_ip: str, source_port: int, attack_type: str,
                     credentials: dict = None, command: str = None, payload: str = None):
    """Log attack to API."""
    try:
        data = {
            "honeypot_port": HONEYPOT_EXTERNAL_PORT,
            "source_ip": source_ip,
            "source_port": source_port,
            "attack_type": attack_type,
            "protocol": "mysql",
            "credentials": credentials,
            "command": command,
            "payload": payload
        }
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(f"{API_URL}/api/attacks/log", json=data)
    except Exception as e:
        logger.error(f"Error logging attack: {e}")


class MySQLSession:
    """Handles a MySQL client session."""
    
    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        self.reader = reader
        self.writer = writer
        self.client_ip, self.client_port = writer.get_extra_info("peername")
        self.sequence = 0
        self.authenticated = False
        self.username = None
        self.salt = os.urandom(20)
    
    def _make_packet(self, payload: bytes) -> bytes:
        """Create MySQL packet with header."""
        length = len(payload)
        header = struct.pack('<I', length)[:3] + bytes([self.sequence])
        self.sequence += 1
        return header + payload
    
    async def send_packet(self, payload: bytes):
        """Send MySQL packet."""
        packet = self._make_packet(payload)
        self.writer.write(packet)
        await self.writer.drain()
    
    async def read_packet(self) -> bytes:
        """Read MySQL packet."""
        header = await self.reader.read(4)
        if len(header) < 4:
            return b""
        length = struct.unpack('<I', header[:3] + b'\x00')[0]
        self.sequence = header[3] + 1
        payload = await self.reader.read(length)
        return payload
    
    async def handle(self):
        """Handle the MySQL session."""
        logger.info(f"MySQL connection from {self.client_ip}:{self.client_port}")
        
        try:
            # Send greeting
            await self._send_greeting()
            
            # Handle authentication
            auth_packet = await self.read_packet()
            if auth_packet:
                await self._handle_auth(auth_packet)
            
            if self.authenticated:
                # Handle queries
                while True:
                    packet = await asyncio.wait_for(self.read_packet(), timeout=60)
                    if not packet:
                        break
                    await self._handle_command(packet)
                    
        except asyncio.TimeoutError:
            pass
        except Exception as e:
            logger.debug(f"Session error: {e}")
        finally:
            self.writer.close()
    
    async def _send_greeting(self):
        """Send MySQL greeting packet."""
        # Protocol version 10, server version, connection id, salt, capabilities, etc.
        version = b"5.7.42-log\x00"
        conn_id = struct.pack('<I', 1)
        salt_part1 = self.salt[:8] + b'\x00'
        caps_low = struct.pack('<H', 0xF7FF)
        charset = b'\x21'  # utf8
        status = struct.pack('<H', 0x0002)
        caps_high = struct.pack('<H', 0x81FF)
        auth_len = b'\x15'
        reserved = b'\x00' * 10
        salt_part2 = self.salt[8:] + b'\x00'
        auth_plugin = b"mysql_native_password\x00"
        
        payload = (b'\x0a' + version + conn_id + salt_part1 + caps_low + 
                   charset + status + caps_high + auth_len + reserved + salt_part2 + auth_plugin)
        await self.send_packet(payload)
    
    async def _handle_auth(self, packet: bytes):
        """Handle authentication packet."""
        try:
            # Parse client handshake response (simplified)
            idx = 4 + 4 + 1 + 23  # Skip capabilities, max_packet, charset, reserved
            # Find null-terminated username
            end = packet.find(b'\x00', idx)
            self.username = packet[idx:end].decode('utf-8', errors='replace')
            
            logger.info(f"MySQL auth: user={self.username} from {self.client_ip}")
            
            # Always accept for honeypot purposes
            self.authenticated = True
            await log_attack(self.client_ip, self.client_port, "login_attempt",
                           credentials={"username": self.username})
            
            # Send OK packet
            await self.send_packet(b'\x00\x00\x00\x02\x00\x00\x00')
            
        except Exception as e:
            logger.debug(f"Auth error: {e}")
            await self.send_packet(b'\x00\x00\x00\x02\x00\x00\x00')
    
    async def _handle_command(self, packet: bytes):
        """Handle MySQL command."""
        if not packet:
            return
        
        cmd = packet[0]
        data = packet[1:]
        
        if cmd == 0x03:  # COM_QUERY
            query = data.decode('utf-8', errors='replace')
            logger.info(f"MySQL query from {self.client_ip}: {query[:100]}")
            await log_attack(self.client_ip, self.client_port, "sql_query", command=query[:500])
            # Send empty result set
            await self.send_packet(b'\x00\x00\x00\x02\x00\x00\x00')
        elif cmd == 0x01:  # COM_QUIT
            logger.info(f"MySQL client quit: {self.client_ip}")
        else:
            await self.send_packet(b'\x00\x00\x00\x02\x00\x00\x00')


async def handle_connection(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    """Handle incoming MySQL connection."""
    session = MySQLSession(reader, writer)
    await session.handle()


async def main():
    """Start the MySQL honeypot server."""
    logger.info(f"Starting MySQL Honeypot: {HONEYPOT_NAME}")
    logger.info(f"Listening on port {HONEYPOT_PORT}")
    logger.info(f"API URL: {API_URL}")

    server = await asyncio.start_server(handle_connection, "0.0.0.0", HONEYPOT_PORT)

    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("MySQL Honeypot shutting down...")

