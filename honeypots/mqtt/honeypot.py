#!/usr/bin/env python3
"""
MQTT Honeypot - Simulates a vulnerable MQTT broker.
Captures connection attempts, subscriptions, and published messages.
"""
import asyncio
import logging
import os
from datetime import datetime
import httpx

# Configuration from environment
HONEYPOT_ID = os.getenv("HONEYPOT_ID", "unknown")
HONEYPOT_NAME = os.getenv("HONEYPOT_NAME", "MQTT Honeypot")
HONEYPOT_PORT = int(os.getenv("HONEYPOT_PORT", "1883"))
HONEYPOT_EXTERNAL_PORT = int(os.getenv("HONEYPOT_EXTERNAL_PORT", os.getenv("HONEYPOT_PORT", "1883")))
API_URL = os.getenv("API_URL", "http://backend:8000")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Setup logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# MQTT Control Packet Types
CONNECT = 0x10
CONNACK = 0x20
PUBLISH = 0x30
SUBSCRIBE = 0x80
SUBACK = 0x90
PINGREQ = 0xC0
PINGRESP = 0xD0
DISCONNECT = 0xE0


async def log_attack(source_ip: str, source_port: int, attack_type: str, 
                     credentials: dict = None, payload: str = None, raw_data: str = None):
    """Send attack log to API."""
    try:
        data = {
            "honeypot_port": HONEYPOT_EXTERNAL_PORT,
            "source_ip": source_ip,
            "source_port": source_port,
            "attack_type": attack_type,
            "protocol": "mqtt",
            "credentials": credentials,
            "payload": payload,
            "raw_data": raw_data
        }
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(f"{API_URL}/api/attacks/log", json=data)
    except Exception as e:
        logger.error(f"Error logging attack: {e}")


class MQTTSession:
    """Handles a single MQTT client session."""
    
    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        self.reader = reader
        self.writer = writer
        self.client_ip, self.client_port = writer.get_extra_info("peername")
        self.client_id = None
        self.username = None
    
    async def handle(self):
        """Handle the MQTT session."""
        logger.info(f"New MQTT connection from {self.client_ip}:{self.client_port}")
        
        try:
            while True:
                # Read fixed header
                header = await asyncio.wait_for(self.reader.read(1), timeout=60)
                if not header:
                    break
                
                packet_type = header[0] & 0xF0
                
                # Read remaining length
                remaining_length = await self._read_remaining_length()
                if remaining_length > 0:
                    payload = await self.reader.read(remaining_length)
                else:
                    payload = b""
                
                await self._handle_packet(packet_type, payload)
                
        except asyncio.TimeoutError:
            pass
        except Exception as e:
            logger.debug(f"Session error: {e}")
        finally:
            self.writer.close()
    
    async def _read_remaining_length(self) -> int:
        """Decode MQTT variable length encoding."""
        multiplier = 1
        value = 0
        while True:
            byte = await self.reader.read(1)
            if not byte:
                return 0
            value += (byte[0] & 127) * multiplier
            if (byte[0] & 128) == 0:
                break
            multiplier *= 128
        return value
    
    async def _handle_packet(self, packet_type: int, payload: bytes):
        """Handle different MQTT packet types."""
        if packet_type == CONNECT:
            await self._handle_connect(payload)
        elif packet_type == PUBLISH:
            await self._handle_publish(payload)
        elif packet_type == SUBSCRIBE:
            await self._handle_subscribe(payload)
        elif packet_type == PINGREQ:
            self.writer.write(bytes([PINGRESP, 0]))
            await self.writer.drain()
        elif packet_type == DISCONNECT:
            logger.info(f"Client disconnected: {self.client_ip}")
    
    async def _handle_connect(self, payload: bytes):
        """Handle CONNECT packet."""
        try:
            # Parse CONNECT packet (simplified)
            idx = 0
            # Protocol name length
            proto_len = (payload[idx] << 8) | payload[idx + 1]
            idx += 2 + proto_len + 1 + 1 + 2  # Skip protocol, version, flags, keepalive
            
            # Client ID
            client_id_len = (payload[idx] << 8) | payload[idx + 1]
            idx += 2
            self.client_id = payload[idx:idx + client_id_len].decode('utf-8', errors='replace')
            idx += client_id_len

            logger.info(f"MQTT CONNECT from {self.client_ip}: client_id={self.client_id}")

            await log_attack(
                self.client_ip, self.client_port, "mqtt_connect",
                payload=f"client_id: {self.client_id}"
            )

            # Send CONNACK (connection accepted)
            self.writer.write(bytes([CONNACK, 2, 0, 0]))
            await self.writer.drain()

        except Exception as e:
            logger.debug(f"Error parsing CONNECT: {e}")
            self.writer.write(bytes([CONNACK, 2, 0, 0]))
            await self.writer.drain()

    async def _handle_publish(self, payload: bytes):
        """Handle PUBLISH packet."""
        try:
            topic_len = (payload[0] << 8) | payload[1]
            topic = payload[2:2 + topic_len].decode('utf-8', errors='replace')
            message = payload[2 + topic_len:].decode('utf-8', errors='replace')

            logger.info(f"MQTT PUBLISH from {self.client_ip}: {topic} = {message[:100]}")

            await log_attack(
                self.client_ip, self.client_port, "mqtt_publish",
                payload=f"topic: {topic}, message: {message[:200]}"
            )
        except Exception as e:
            logger.debug(f"Error parsing PUBLISH: {e}")

    async def _handle_subscribe(self, payload: bytes):
        """Handle SUBSCRIBE packet."""
        try:
            # Skip packet identifier
            topic_len = (payload[2] << 8) | payload[3]
            topic = payload[4:4 + topic_len].decode('utf-8', errors='replace')

            logger.info(f"MQTT SUBSCRIBE from {self.client_ip}: {topic}")

            await log_attack(
                self.client_ip, self.client_port, "mqtt_subscribe",
                payload=f"topic: {topic}"
            )

            # Send SUBACK
            packet_id = payload[0:2]
            self.writer.write(bytes([SUBACK, 3]) + packet_id + bytes([0]))
            await self.writer.drain()
        except Exception as e:
            logger.debug(f"Error parsing SUBSCRIBE: {e}")


async def handle_connection(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    """Handle incoming MQTT connection."""
    session = MQTTSession(reader, writer)
    await session.handle()


async def main():
    """Start the MQTT honeypot server."""
    logger.info(f"Starting MQTT Honeypot: {HONEYPOT_NAME}")
    logger.info(f"Listening on port {HONEYPOT_PORT}")
    logger.info(f"API URL: {API_URL}")

    server = await asyncio.start_server(handle_connection, "0.0.0.0", HONEYPOT_PORT)

    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("MQTT Honeypot shutting down...")

