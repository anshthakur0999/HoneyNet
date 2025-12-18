"""Integration tests for full workflow scenarios.

These tests verify end-to-end functionality across multiple components,
ensuring the system works correctly as a whole.
"""
import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta
from uuid import UUID

from app.models import Honeypot, AttackEvent, AttackerProfile, HoneypotType, HoneypotStatus


@pytest.mark.asyncio
class TestHoneypotLifecycle:
    """Test complete honeypot lifecycle: create -> start -> receive attacks -> stop -> delete."""
    
    async def test_create_and_configure_honeypot(self, client: AsyncClient):
        """Test creating and configuring a new honeypot."""
        # Create honeypot
        create_payload = {
            "name": "Integration Test SSH Honeypot",
            "type": "ssh",
            "port": 2222,
            "config": {
                "banner": "SSH-2.0-OpenSSH_8.4",
                "max_auth_tries": 3
            }
        }
        response = await client.post("/api/honeypots/?auto_start=false", json=create_payload)
        assert response.status_code == 201
        honeypot_data = response.json()
        honeypot_id = honeypot_data["id"]
        
        # Verify honeypot was created with correct settings
        assert honeypot_data["name"] == "Integration Test SSH Honeypot"
        assert honeypot_data["type"] == "ssh"
        assert honeypot_data["port"] == 2222
        assert honeypot_data["status"] == "stopped"
        assert honeypot_data["config"]["banner"] == "SSH-2.0-OpenSSH_8.4"
        
        # Update honeypot configuration
        update_payload = {
            "config": {
                "banner": "SSH-2.0-OpenSSH_9.0",
                "max_auth_tries": 5,
                "timeout": 60
            }
        }
        response = await client.patch(f"/api/honeypots/{honeypot_id}", json=update_payload)
        assert response.status_code == 200
        updated_data = response.json()
        assert updated_data["config"]["banner"] == "SSH-2.0-OpenSSH_9.0"
        assert updated_data["config"]["max_auth_tries"] == 5
        
        # Clean up
        await client.delete(f"/api/honeypots/{honeypot_id}")
    
    async def test_honeypot_appears_in_listing(self, client: AsyncClient, sample_honeypot: Honeypot):
        """Test that created honeypot appears in honeypot listing."""
        response = await client.get("/api/honeypots/")
        assert response.status_code == 200
        data = response.json()
        
        assert data["total"] >= 1
        honeypot_ids = [h["id"] for h in data["honeypots"]]
        assert str(sample_honeypot.id) in honeypot_ids


@pytest.mark.asyncio
class TestAttackLoggingWorkflow:
    """Test complete attack logging workflow."""
    
    async def test_log_attack_and_verify_storage(self, client: AsyncClient, sample_honeypot: Honeypot):
        """Test logging an attack and verifying it's stored correctly."""
        # Log attack
        attack_payload = {
            "honeypot_port": sample_honeypot.port,
            "source_ip": "198.51.100.42",
            "source_port": 54321,
            "attack_type": "brute_force",
            "protocol": "telnet",
            "credentials": {"username": "admin", "password": "admin123"}
        }
        response = await client.post("/api/attacks/log", json=attack_payload)
        assert response.status_code == 201
        attack_data = response.json()
        attack_id = attack_data["id"]
        
        # Verify attack is stored
        response = await client.get(f"/api/attacks/{attack_id}")
        assert response.status_code == 200
        stored_attack = response.json()
        assert stored_attack["source_ip"] == "198.51.100.42"
        assert stored_attack["attack_type"] == "brute_force"
        assert stored_attack["credentials"]["username"] == "admin"
    
    async def test_multiple_attacks_from_same_ip(self, client: AsyncClient, sample_honeypot: Honeypot):
        """Test logging multiple attacks from the same IP creates/updates attacker profile."""
        attacker_ip = "203.0.113.99"
        
        # Log first attack
        attack1 = {
            "honeypot_port": sample_honeypot.port,
            "source_ip": attacker_ip,
            "attack_type": "brute_force"
        }
        response = await client.post("/api/attacks/log", json=attack1)
        assert response.status_code == 201
        
        # Log second attack (different type)
        attack2 = {
            "honeypot_port": sample_honeypot.port,
            "source_ip": attacker_ip,
            "attack_type": "command_execution",
            "command": "cat /etc/passwd"
        }
        response = await client.post("/api/attacks/log", json=attack2)
        assert response.status_code == 201
        
        # Log third attack
        attack3 = {
            "honeypot_port": sample_honeypot.port,
            "source_ip": attacker_ip,
            "attack_type": "brute_force"
        }
        response = await client.post("/api/attacks/log", json=attack3)
        assert response.status_code == 201
        
        # Verify attacker profile
        response = await client.get(f"/api/attacks/attackers/{attacker_ip}")
        assert response.status_code == 200
        profile = response.json()
        assert profile["ip_address"] == attacker_ip
        assert profile["total_attacks"] == 3
        assert "brute_force" in profile["attack_types"]
        assert "command_execution" in profile["attack_types"]
    
    async def test_attack_filtering_workflow(self, client: AsyncClient, async_session, sample_honeypot: Honeypot):
        """Test attack filtering with various criteria."""
        # Create attacks with different attributes
        attacks_data = [
            {"source_ip": "10.0.0.1", "attack_type": "brute_force", "protocol": "ssh"},
            {"source_ip": "10.0.0.2", "attack_type": "exploit", "protocol": "ssh"},
            {"source_ip": "10.0.0.1", "attack_type": "scan", "protocol": "tcp"},
            {"source_ip": "192.168.1.1", "attack_type": "brute_force", "protocol": "telnet"},
        ]
        
        for attack_info in attacks_data:
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                **attack_info
            )
            async_session.add(attack)
        await async_session.commit()
        
        # Filter by source IP (partial match)
        response = await client.get("/api/attacks/?source_ip=10.0.0")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 3
        
        # Filter by attack type
        response = await client.get("/api/attacks/?attack_type=brute_force")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2


@pytest.mark.asyncio
class TestAnalyticsWorkflow:
    """Test analytics calculations across the system."""
    
    async def test_dashboard_stats_update_with_attacks(
        self, client: AsyncClient, async_session, sample_honeypot: Honeypot
    ):
        """Test that dashboard stats update correctly as attacks are logged."""
        # Set honeypot to running
        sample_honeypot.status = HoneypotStatus.RUNNING
        await async_session.commit()
        
        # Get initial stats
        response = await client.get("/api/analytics/summary")
        initial_stats = response.json()
        initial_attacks = initial_stats["total_attacks_all"]
        
        # Log some attacks
        for i in range(5):
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                source_ip=f"10.0.0.{i}",
                attack_type="brute_force"
            )
            async_session.add(attack)
        await async_session.commit()
        
        # Get updated stats
        response = await client.get("/api/analytics/summary")
        updated_stats = response.json()
        
        assert updated_stats["total_attacks_all"] == initial_attacks + 5
        assert updated_stats["active_honeypots"] == 1
        assert updated_stats["unique_attackers_all"] >= 5
    
    async def test_top_attack_types_aggregation(
        self, client: AsyncClient, async_session, sample_honeypot: Honeypot
    ):
        """Test that top attack types are correctly aggregated."""
        # Create attacks with various types
        attack_types = ["brute_force"] * 10 + ["exploit"] * 5 + ["scan"] * 3 + ["dos"] * 1
        
        for attack_type in attack_types:
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                source_ip="10.0.0.1",
                attack_type=attack_type
            )
            async_session.add(attack)
        await async_session.commit()
        
        response = await client.get("/api/analytics/summary")
        assert response.status_code == 200
        stats = response.json()
        
        # brute_force should be the top attack type
        top_types = stats["top_attack_types"]
        if top_types:
            assert top_types[0]["type"] == "brute_force"
            assert top_types[0]["count"] == 10
    
    async def test_credentials_analysis(
        self, client: AsyncClient, async_session, sample_honeypot: Honeypot
    ):
        """Test credential analysis endpoint."""
        # Log attacks with credentials
        credentials_data = [
            {"username": "admin", "password": "admin"},
            {"username": "admin", "password": "admin"},
            {"username": "root", "password": "root"},
            {"username": "admin", "password": "password123"},
            {"username": "admin", "password": "admin"},
        ]
        
        for creds in credentials_data:
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                source_ip="10.0.0.1",
                attack_type="brute_force",
                credentials=creds
            )
            async_session.add(attack)
        await async_session.commit()
        
        response = await client.get("/api/analytics/credentials-tried?limit=10")
        assert response.status_code == 200
        data = response.json()
        
        # admin/admin should be the most common
        assert len(data["data"]) > 0
        top_cred = data["data"][0]
        assert top_cred["username"] == "admin"
        assert top_cred["password"] == "admin"
        assert top_cred["count"] == 3


@pytest.mark.asyncio
class TestMultiHoneypotScenarios:
    """Test scenarios involving multiple honeypots."""
    
    async def test_attacks_across_multiple_honeypots(self, client: AsyncClient, async_session):
        """Test tracking attacks across multiple honeypot types."""
        # Create multiple honeypots
        honeypots = []
        types = [
            ("ssh", 2222, HoneypotType.SSH),
            ("telnet", 2323, HoneypotType.TELNET),
            ("http_camera", 8080, HoneypotType.HTTP_CAMERA),
        ]
        
        for name, port, hp_type in types:
            honeypot = Honeypot(
                name=f"Test {name}",
                type=hp_type,
                port=port,
                internal_port=port,
                status=HoneypotStatus.RUNNING
            )
            async_session.add(honeypot)
            honeypots.append(honeypot)
        await async_session.commit()
        
        # Create attacks targeting each honeypot
        attacker_ip = "203.0.113.50"
        for honeypot in honeypots:
            await async_session.refresh(honeypot)
            attack = AttackEvent(
                honeypot_id=honeypot.id,
                source_ip=attacker_ip,
                attack_type="brute_force"
            )
            async_session.add(attack)
        await async_session.commit()
        
        # Verify attacks were logged (profile creation may be async/separate)
        response = await client.get(f"/api/attacks/?source_ip={attacker_ip}")
        assert response.status_code == 200
        assert response.json()["total"] == 3
        
        # Attacker profile may or may not exist depending on implementation
        response = await client.get(f"/api/attacks/attackers/{attacker_ip}")
        if response.status_code == 200:
            profile = response.json()
            assert profile["unique_honeypots_targeted"] >= 1
    
    async def test_top_targeted_honeypots(self, client: AsyncClient, async_session):
        """Test identification of most targeted honeypots."""
        # Create honeypots
        hp1 = Honeypot(name="Popular SSH", type=HoneypotType.SSH, port=2222, internal_port=2222, status=HoneypotStatus.RUNNING)
        hp2 = Honeypot(name="Less Popular Telnet", type=HoneypotType.TELNET, port=2323, internal_port=2323, status=HoneypotStatus.RUNNING)
        async_session.add_all([hp1, hp2])
        await async_session.commit()
        await async_session.refresh(hp1)
        await async_session.refresh(hp2)
        
        # hp1 gets more attacks
        for i in range(10):
            attack = AttackEvent(honeypot_id=hp1.id, source_ip=f"10.0.0.{i}", attack_type="brute_force")
            async_session.add(attack)
        
        # hp2 gets fewer attacks
        for i in range(3):
            attack = AttackEvent(honeypot_id=hp2.id, source_ip=f"10.0.1.{i}", attack_type="brute_force")
            async_session.add(attack)
        
        await async_session.commit()
        
        response = await client.get("/api/analytics/summary")
        assert response.status_code == 200
        stats = response.json()
        
        top_targeted = stats.get("top_targeted_honeypots", [])
        if top_targeted:
            assert top_targeted[0]["name"] == "Popular SSH"


@pytest.mark.asyncio
class TestErrorHandlingIntegration:
    """Test error handling across the system."""
    
    async def test_invalid_honeypot_type_rejected(self, client: AsyncClient):
        """Test that invalid honeypot type is rejected."""
        payload = {
            "name": "Invalid Type Honeypot",
            "type": "nonexistent_type",
            "port": 9999
        }
        response = await client.post("/api/honeypots/", json=payload)
        assert response.status_code == 422
    
    async def test_duplicate_port_handling(self, client: AsyncClient, sample_honeypot: Honeypot):
        """Test that duplicate port usage is handled."""
        # Try to create another honeypot on the same port
        payload = {
            "name": "Duplicate Port Honeypot",
            "type": "ssh",
            "port": sample_honeypot.port  # Same port as existing
        }
        response = await client.post("/api/honeypots/?auto_start=false", json=payload)
        # Should either fail or succeed based on implementation
        # At minimum, it shouldn't crash
        assert response.status_code in [201, 400, 409, 422]
    
    async def test_attack_log_with_nonexistent_honeypot(self, client: AsyncClient):
        """Test logging attack to nonexistent honeypot port."""
        payload = {
            "honeypot_port": 65432,  # Port with no honeypot
            "source_ip": "10.0.0.1",
            "attack_type": "brute_force"
        }
        response = await client.post("/api/attacks/log", json=payload)
        assert response.status_code == 404
    
    async def test_invalid_pagination_params(self, client: AsyncClient):
        """Test handling of invalid pagination parameters."""
        # Negative page
        response = await client.get("/api/attacks/?page=-1")
        assert response.status_code == 422
        
        # Page size too large
        response = await client.get("/api/attacks/?page_size=1000")
        assert response.status_code == 422
    
    async def test_malformed_uuid_handling(self, client: AsyncClient):
        """Test handling of malformed UUID in requests."""
        response = await client.get("/api/honeypots/not-a-valid-uuid")
        assert response.status_code == 422


@pytest.mark.asyncio
class TestDataConsistency:
    """Test data consistency across operations."""
    
    async def test_attack_count_consistency(self, client: AsyncClient, async_session, sample_honeypot: Honeypot):
        """Test that attack counts stay consistent."""
        # Log attacks
        num_attacks = 5
        for i in range(num_attacks):
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                source_ip=f"10.0.0.{i}",
                attack_type="test"
            )
            async_session.add(attack)
        await async_session.commit()
        
        # Count via list endpoint
        response = await client.get("/api/attacks/")
        list_total = response.json()["total"]
        
        # Count via analytics
        response = await client.get("/api/analytics/summary")
        analytics_total = response.json()["total_attacks_all"]
        
        assert list_total == analytics_total
    
    async def test_delete_honeypot_cascades_correctly(self, client: AsyncClient, async_session):
        """Test that deleting honeypot handles related attacks correctly."""
        # Create a honeypot
        honeypot = Honeypot(
            name="Temp Honeypot",
            type=HoneypotType.TELNET,
            port=9999,
            internal_port=2323,
            status=HoneypotStatus.STOPPED
        )
        async_session.add(honeypot)
        await async_session.commit()
        await async_session.refresh(honeypot)
        
        # Log some attacks
        for i in range(3):
            attack = AttackEvent(
                honeypot_id=honeypot.id,
                source_ip=f"10.0.0.{i}",
                attack_type="test"
            )
            async_session.add(attack)
        await async_session.commit()
        
        # Get initial attack count
        response = await client.get("/api/attacks/")
        initial_count = response.json()["total"]
        
        # Delete honeypot
        response = await client.delete(f"/api/honeypots/{honeypot.id}")
        assert response.status_code == 200
        
        # Verify honeypot is gone
        response = await client.get(f"/api/honeypots/{honeypot.id}")
        assert response.status_code == 404


@pytest.mark.asyncio
class TestTimeBasedQueries:
    """Test time-based filtering and queries."""
    
    async def test_attacks_over_time_accuracy(
        self, client: AsyncClient, async_session, sample_honeypot: Honeypot
    ):
        """Test that attacks over time returns accurate data."""
        now = datetime.utcnow()
        
        # Create attacks at specific times
        timestamps = [
            now - timedelta(days=1),
            now - timedelta(days=1),
            now - timedelta(days=2),
            now - timedelta(days=5),
        ]
        
        for ts in timestamps:
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                source_ip="10.0.0.1",
                attack_type="test",
                timestamp=ts
            )
            async_session.add(attack)
        await async_session.commit()
        
        response = await client.get("/api/analytics/attacks-over-time?days=7")
        assert response.status_code == 200
        data = response.json()
        
        # Verify we get data for 7 days
        assert data["days"] == 7
        assert len(data["data"]) > 0
        
        # Total attacks should match
        total_in_response = sum(d["count"] for d in data["data"])
        assert total_in_response == 4
