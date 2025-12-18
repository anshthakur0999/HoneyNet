"""Tests for attacks router endpoints."""
import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta
from uuid import uuid4

from app.models import Honeypot, AttackEvent, AttackerProfile


@pytest.mark.asyncio
class TestAttacksRouter:
    """Test cases for /api/attacks endpoints."""
    
    async def test_list_attacks_empty(self, client: AsyncClient):
        """Test listing attacks when none exist."""
        response = await client.get("/api/attacks/")
        assert response.status_code == 200
        data = response.json()
        assert data["attacks"] == []
        assert data["total"] == 0
        assert data["page"] == 1

    async def test_list_attacks(self, client: AsyncClient, sample_attack_event: AttackEvent):
        """Test listing attacks."""
        response = await client.get("/api/attacks/")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert len(data["attacks"]) == 1
        assert data["attacks"][0]["source_ip"] == "192.168.1.100"
        assert data["attacks"][0]["attack_type"] == "brute_force"
        assert data["attacks"][0]["protocol"] == "telnet"
    
    async def test_list_attacks_with_pagination(self, client: AsyncClient, async_session, sample_honeypot: Honeypot):
        """Test listing attacks with pagination."""
        # Create multiple attacks
        for i in range(15):
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                source_ip=f"192.168.1.{i}",
                attack_type="brute_force",
                protocol="telnet"
            )
            async_session.add(attack)
        await async_session.commit()
        
        # Test with page size
        response = await client.get("/api/attacks/?page=1&page_size=10")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 15
        assert len(data["attacks"]) == 10
        assert data["page"] == 1

        # Test second page
        response = await client.get("/api/attacks/?page=2&page_size=10")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 15
        assert len(data["attacks"]) == 5
        assert data["page"] == 2
    
    async def test_filter_attacks_by_honeypot(self, client: AsyncClient, async_session, sample_honeypot: Honeypot):
        """Test filtering attacks by honeypot ID."""
        # Create another honeypot
        from app.models import HoneypotType, HoneypotStatus
        honeypot2 = Honeypot(name="Test SSH", type=HoneypotType.SSH, port=2222, internal_port=2222, status=HoneypotStatus.STOPPED)
        async_session.add(honeypot2)
        await async_session.commit()
        await async_session.refresh(honeypot2)
        
        # Create attacks for both honeypots
        attack1 = AttackEvent(honeypot_id=sample_honeypot.id, source_ip="1.1.1.1", attack_type="test")
        attack2 = AttackEvent(honeypot_id=honeypot2.id, source_ip="2.2.2.2", attack_type="test")
        async_session.add_all([attack1, attack2])
        await async_session.commit()
        
        # Filter by first honeypot
        response = await client.get(f"/api/attacks/?honeypot_id={sample_honeypot.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert len(data["attacks"]) == 1
        assert data["attacks"][0]["source_ip"] == "1.1.1.1"

    async def test_filter_attacks_by_source_ip(self, client: AsyncClient, async_session, sample_honeypot: Honeypot):
        """Test filtering attacks by source IP."""
        # Create attacks from different IPs
        attack1 = AttackEvent(honeypot_id=sample_honeypot.id, source_ip="10.0.0.1", attack_type="test")
        attack2 = AttackEvent(honeypot_id=sample_honeypot.id, source_ip="10.0.0.2", attack_type="test")
        async_session.add_all([attack1, attack2])
        await async_session.commit()

        response = await client.get("/api/attacks/?source_ip=10.0.0.1")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert len(data["attacks"]) == 1
        assert data["attacks"][0]["source_ip"] == "10.0.0.1"

    async def test_filter_attacks_by_type(self, client: AsyncClient, async_session, sample_honeypot: Honeypot):
        """Test filtering attacks by attack type."""
        attack1 = AttackEvent(honeypot_id=sample_honeypot.id, source_ip="1.1.1.1", attack_type="brute_force")
        attack2 = AttackEvent(honeypot_id=sample_honeypot.id, source_ip="2.2.2.2", attack_type="exploit")
        async_session.add_all([attack1, attack2])
        await async_session.commit()

        response = await client.get("/api/attacks/?attack_type=brute_force")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert len(data["attacks"]) == 1
        assert data["attacks"][0]["attack_type"] == "brute_force"
    
    async def test_get_recent_attacks(self, client: AsyncClient, sample_attack_event: AttackEvent):
        """Test getting recent attacks."""
        response = await client.get("/api/attacks/recent?limit=10")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["source_ip"] == "192.168.1.100"
    
    async def test_get_attack_by_id(self, client: AsyncClient, sample_attack_event: AttackEvent):
        """Test getting a specific attack by ID."""
        response = await client.get(f"/api/attacks/{sample_attack_event.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == sample_attack_event.id
        assert data["source_ip"] == "192.168.1.100"

    async def test_get_attack_not_found(self, client: AsyncClient):
        """Test getting a non-existent attack."""
        fake_id = 999999
        response = await client.get(f"/api/attacks/{fake_id}")
        assert response.status_code == 404
    
    async def test_log_attack(self, client: AsyncClient, sample_honeypot: Honeypot):
        """Test logging a new attack event."""
        payload = {
            "honeypot_port": sample_honeypot.port,
            "source_ip": "203.0.113.45",
            "source_port": 12345,
            "attack_type": "brute_force",
            "protocol": "ssh",
            "credentials": {"username": "root", "password": "toor"},
            "command": "ls -la"
        }
        response = await client.post("/api/attacks/log", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["source_ip"] == "203.0.113.45"
        assert data["attack_type"] == "brute_force"
        assert "id" in data

    async def test_log_attack_invalid_honeypot(self, client: AsyncClient):
        """Test logging attack with invalid honeypot port."""
        payload = {
            "honeypot_port": 99999,
            "source_ip": "1.1.1.1",
            "attack_type": "test"
        }
        response = await client.post("/api/attacks/log", json=payload)
        assert response.status_code == 404

    async def test_get_attack_types(self, client: AsyncClient, async_session, sample_honeypot: Honeypot):
        """Test getting list of attack types."""
        # Create attacks with different types
        types = ["brute_force", "exploit", "scan", "brute_force"]
        for attack_type in types:
            attack = AttackEvent(honeypot_id=sample_honeypot.id, source_ip="1.1.1.1", attack_type=attack_type)
            async_session.add(attack)
        await async_session.commit()

        response = await client.get("/api/attacks/types/list")
        assert response.status_code == 200
        data = response.json()
        attack_types = data["attack_types"]
        assert len(attack_types) == 3  # Unique types
        assert "brute_force" in attack_types
        assert "exploit" in attack_types
        assert "scan" in attack_types

    async def test_get_attacker_profiles(self, client: AsyncClient, async_session):
        """Test getting attacker profiles."""
        # Create attacker profiles
        profile1 = AttackerProfile(
            ip_address="10.0.0.1",
            total_attacks=50,
            unique_honeypots_targeted=3,
            threat_score=75.0,
            attack_types=["brute_force", "exploit"]
        )
        profile2 = AttackerProfile(
            ip_address="10.0.0.2",
            total_attacks=10,
            unique_honeypots_targeted=1,
            threat_score=25.0,
            attack_types=["scan"]
        )
        async_session.add_all([profile1, profile2])
        await async_session.commit()

        response = await client.get("/api/attacks/attackers/profiles")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["ip_address"] in ["10.0.0.1", "10.0.0.2"]

    async def test_get_attacker_by_ip(self, client: AsyncClient, async_session):
        """Test getting specific attacker profile by IP."""
        profile = AttackerProfile(
            ip_address="203.0.113.100",
            total_attacks=100,
            unique_honeypots_targeted=5,
            threat_score=90.0,
            attack_types=["brute_force", "exploit", "scan"]
        )
        async_session.add(profile)
        await async_session.commit()

        response = await client.get("/api/attacks/attackers/203.0.113.100")
        assert response.status_code == 200
        data = response.json()
        assert data["ip_address"] == "203.0.113.100"
        assert data["total_attacks"] == 100
        assert data["threat_score"] == 90.0

    async def test_get_attacker_not_found(self, client: AsyncClient):
        """Test getting non-existent attacker profile."""
        response = await client.get("/api/attacks/attackers/1.2.3.4")
        assert response.status_code == 404

    async def test_delete_all_attacks(self, client: AsyncClient, sample_attack_event: AttackEvent):
        """Test deleting all attack events."""
        response = await client.delete("/api/attacks/")
        assert response.status_code == 200
        assert "deleted" in response.json()["message"].lower()

        # Verify attacks are deleted
        get_response = await client.get("/api/attacks/")
        assert get_response.status_code == 200
        data = get_response.json()
        assert data["total"] == 0
        assert len(data["attacks"]) == 0

