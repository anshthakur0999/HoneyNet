"""Tests for WebSocket real-time notifications."""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime

from app.models import AttackEvent, Honeypot


@pytest.mark.asyncio
class TestWebSocketBroadcast:
    """Test WebSocket broadcast functionality for attack notifications.
    
    NOTE: These tests verify that attacks are logged correctly.
    WebSocket broadcasting is handled by Socket.IO in main.py, not attack_logger.
    """
    
    async def test_attack_logged_successfully(
        self, client, async_session, sample_honeypot: Honeypot
    ):
        """Test that attack is logged and can be retrieved."""
        attack_payload = {
            "honeypot_port": sample_honeypot.port,
            "source_ip": "10.0.0.1",
            "attack_type": "brute_force"
        }
        
        response = await client.post("/api/attacks/log", json=attack_payload)
        assert response.status_code == 201
        
        attack_data = response.json()
        assert attack_data["source_ip"] == "10.0.0.1"
        assert attack_data["attack_type"] == "brute_force"
    
    async def test_attack_contains_all_fields(
        self, client, async_session, sample_honeypot: Honeypot
    ):
        """Test that logged attack contains all necessary information."""
        attack_payload = {
            "honeypot_port": sample_honeypot.port,
            "source_ip": "192.168.1.100",
            "source_port": 54321,
            "attack_type": "brute_force",
            "protocol": "ssh",
            "credentials": {"username": "admin", "password": "test"}
        }
        
        response = await client.post("/api/attacks/log", json=attack_payload)
        assert response.status_code == 201
        
        data = response.json()
        assert data["source_ip"] == "192.168.1.100"
        assert data["source_port"] == 54321
        assert data["attack_type"] == "brute_force"
        assert data["protocol"] == "ssh"
        assert data["credentials"]["username"] == "admin"


@pytest.mark.asyncio
class TestRealtimeStats:
    """Test real-time statistics updates."""
    
    async def test_stats_update_frequency(
        self, client, async_session, sample_honeypot: Honeypot
    ):
        """Test that stats are updated in reasonable time after attacks."""
        # Get initial stats
        response = await client.get("/api/analytics/summary")
        initial_total = response.json()["total_attacks_all"]
        
        # Log attack
        attack_payload = {
            "honeypot_port": sample_honeypot.port,
            "source_ip": "10.0.0.1",
            "attack_type": "test"
        }
        await client.post("/api/attacks/log", json=attack_payload)
        
        # Stats should be updated immediately (no caching)
        response = await client.get("/api/analytics/summary")
        new_total = response.json()["total_attacks_all"]
        
        assert new_total == initial_total + 1
