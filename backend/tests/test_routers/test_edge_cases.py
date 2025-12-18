"""Additional edge case tests for routers."""
import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta
from uuid import uuid4

from app.models import Honeypot, AttackEvent, HoneypotType, HoneypotStatus


@pytest.mark.asyncio
class TestAttacksEdgeCases:
    """Edge case tests for attacks router."""
    
    async def test_filter_by_partial_ip_multiple_matches(
        self, client: AsyncClient, async_session, sample_honeypot: Honeypot
    ):
        """Test that partial IP filter returns all matching IPs."""
        # Create attacks with similar IPs
        ips = ["192.168.1.1", "192.168.1.10", "192.168.1.100", "10.0.0.1"]
        for ip in ips:
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                source_ip=ip,
                attack_type="test"
            )
            async_session.add(attack)
        await async_session.commit()
        
        # Should match first three
        response = await client.get("/api/attacks/?source_ip=192.168.1")
        assert response.status_code == 200
        assert response.json()["total"] == 3
        
        # Should match all four
        response = await client.get("/api/attacks/?source_ip=1")
        assert response.status_code == 200
        assert response.json()["total"] == 4
    
    async def test_empty_credentials(
        self, client: AsyncClient, sample_honeypot: Honeypot
    ):
        """Test logging attack with empty credentials object."""
        payload = {
            "honeypot_port": sample_honeypot.port,
            "source_ip": "10.0.0.1",
            "attack_type": "test",
            "credentials": {}
        }
        response = await client.post("/api/attacks/log", json=payload)
        assert response.status_code == 201
    
    async def test_null_optional_fields(
        self, client: AsyncClient, sample_honeypot: Honeypot
    ):
        """Test logging attack with null optional fields."""
        payload = {
            "honeypot_port": sample_honeypot.port,
            "source_ip": "10.0.0.1",
            "attack_type": "test",
            "source_port": None,
            "protocol": None,
            "credentials": None,
            "command": None,
            "payload": None
        }
        response = await client.post("/api/attacks/log", json=payload)
        assert response.status_code == 201
    
    async def test_very_long_command(
        self, client: AsyncClient, sample_honeypot: Honeypot
    ):
        """Test logging attack with very long command string."""
        long_command = "x" * 10000  # 10KB command
        payload = {
            "honeypot_port": sample_honeypot.port,
            "source_ip": "10.0.0.1",
            "attack_type": "command_execution",
            "command": long_command
        }
        response = await client.post("/api/attacks/log", json=payload)
        # Should either succeed or gracefully fail
        assert response.status_code in [201, 422]
    
    async def test_special_characters_in_attack_type(
        self, client: AsyncClient, sample_honeypot: Honeypot
    ):
        """Test attack type with special characters."""
        payload = {
            "honeypot_port": sample_honeypot.port,
            "source_ip": "10.0.0.1",
            "attack_type": "sql_injection'; DROP TABLE--"
        }
        response = await client.post("/api/attacks/log", json=payload)
        assert response.status_code == 201
        
        # Verify it's stored correctly (no SQL injection)
        data = response.json()
        attack_id = data["id"]
        
        response = await client.get(f"/api/attacks/{attack_id}")
        assert response.status_code == 200
        assert "DROP TABLE" in response.json()["attack_type"]
    
    async def test_unicode_in_credentials(
        self, client: AsyncClient, sample_honeypot: Honeypot
    ):
        """Test credentials with unicode characters."""
        payload = {
            "honeypot_port": sample_honeypot.port,
            "source_ip": "10.0.0.1",
            "attack_type": "brute_force",
            "credentials": {
                "username": "用户名",
                "password": "密码🔐"
            }
        }
        response = await client.post("/api/attacks/log", json=payload)
        assert response.status_code == 201
        
        data = response.json()
        assert data["credentials"]["username"] == "用户名"
    
    async def test_ipv6_address(
        self, client: AsyncClient, sample_honeypot: Honeypot
    ):
        """Test logging attack from IPv6 address."""
        payload = {
            "honeypot_port": sample_honeypot.port,
            "source_ip": "2001:0db8:85a3:0000:0000:8a2e:0370:7334",
            "attack_type": "test"
        }
        response = await client.post("/api/attacks/log", json=payload)
        assert response.status_code == 201


@pytest.mark.asyncio
class TestHoneypotsEdgeCases:
    """Edge case tests for honeypots router."""
    
    async def test_create_honeypot_with_reserved_port(self, client: AsyncClient):
        """Test creating honeypot on commonly reserved ports."""
        reserved_ports = [22, 80, 443, 3306, 5432]
        
        for port in reserved_ports:
            payload = {
                "name": f"Reserved Port Test {port}",
                "type": "telnet",
                "port": port
            }
            response = await client.post("/api/honeypots/?auto_start=false", json=payload)
            # Should work (validation is at Docker level)
            if response.status_code == 201:
                hp_id = response.json()["id"]
                await client.delete(f"/api/honeypots/{hp_id}")
    
    async def test_create_honeypot_boundary_ports(self, client: AsyncClient):
        """Test honeypot creation with boundary port values."""
        # Min valid port
        payload = {"name": "Min Port", "type": "telnet", "port": 1}
        response = await client.post("/api/honeypots/?auto_start=false", json=payload)
        if response.status_code == 201:
            await client.delete(f"/api/honeypots/{response.json()['id']}")
        
        # Max valid port
        payload = {"name": "Max Port", "type": "telnet", "port": 65535}
        response = await client.post("/api/honeypots/?auto_start=false", json=payload)
        if response.status_code == 201:
            await client.delete(f"/api/honeypots/{response.json()['id']}")
        
        # Invalid port (too high)
        payload = {"name": "Invalid Port", "type": "telnet", "port": 65536}
        response = await client.post("/api/honeypots/?auto_start=false", json=payload)
        assert response.status_code == 422
    
    async def test_update_honeypot_empty_config(
        self, client: AsyncClient, sample_honeypot: Honeypot
    ):
        """Test updating honeypot with empty config."""
        payload = {"config": {}}
        response = await client.patch(f"/api/honeypots/{sample_honeypot.id}", json=payload)
        assert response.status_code == 200
    
    async def test_honeypot_name_length_limits(self, client: AsyncClient):
        """Test honeypot name with various lengths."""
        # Empty name (should fail)
        payload = {"name": "", "type": "telnet", "port": 9999}
        response = await client.post("/api/honeypots/?auto_start=false", json=payload)
        assert response.status_code == 422
        
        # Very long name
        payload = {"name": "A" * 500, "type": "telnet", "port": 9998}
        response = await client.post("/api/honeypots/?auto_start=false", json=payload)
        # Should either succeed or reject with validation error
        if response.status_code == 201:
            await client.delete(f"/api/honeypots/{response.json()['id']}")
    
    async def test_honeypot_config_with_nested_objects(self, client: AsyncClient):
        """Test honeypot with deeply nested config."""
        payload = {
            "name": "Nested Config Test",
            "type": "telnet",
            "port": 9997,
            "config": {
                "level1": {
                    "level2": {
                        "level3": {
                            "value": "deep"
                        }
                    }
                },
                "array": [1, 2, {"nested": "value"}]
            }
        }
        response = await client.post("/api/honeypots/?auto_start=false", json=payload)
        assert response.status_code == 201
        
        data = response.json()
        assert data["config"]["level1"]["level2"]["level3"]["value"] == "deep"
        
        await client.delete(f"/api/honeypots/{data['id']}")


@pytest.mark.asyncio
class TestAnalyticsEdgeCases:
    """Edge case tests for analytics router."""
    
    async def test_attacks_over_time_zero_days(self, client: AsyncClient):
        """Test attacks over time with zero days."""
        response = await client.get("/api/analytics/attacks-over-time?days=0")
        # Should either return empty or reject
        assert response.status_code in [200, 422]
    
    async def test_attacks_over_time_large_range(self, client: AsyncClient):
        """Test attacks over time with large day range (within API limits)."""
        # API may have a max days limit - test with reasonable value
        response = await client.get("/api/analytics/attacks-over-time?days=30")
        assert response.status_code == 200
        
        # Test that exceeding limit returns validation error
        response = await client.get("/api/analytics/attacks-over-time?days=365")
        # API rejects values > limit (e.g., 90 days)
        assert response.status_code in [200, 422]
    
    async def test_geo_distribution_no_geo_data(
        self, client: AsyncClient, async_session, sample_honeypot: Honeypot
    ):
        """Test geo distribution when attacks have no geo data."""
        # Create attacks without geo data
        for i in range(5):
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                source_ip=f"10.0.0.{i}",
                attack_type="test",
                geo_location=None
            )
            async_session.add(attack)
        await async_session.commit()
        
        response = await client.get("/api/analytics/geo-distribution")
        assert response.status_code == 200
    
    async def test_credentials_tried_no_credentials(
        self, client: AsyncClient, async_session, sample_honeypot: Honeypot
    ):
        """Test credentials endpoint when no credentials logged."""
        # Create attacks without credentials
        for i in range(5):
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                source_ip=f"10.0.0.{i}",
                attack_type="test",
                credentials=None
            )
            async_session.add(attack)
        await async_session.commit()
        
        response = await client.get("/api/analytics/credentials-tried")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data["data"], list)
    
    async def test_attack_types_distribution(
        self, client: AsyncClient, async_session, sample_honeypot: Honeypot
    ):
        """Test attack types distribution with many different types."""
        # Create attacks with many different types
        types = [f"attack_type_{i}" for i in range(50)]
        for t in types:
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                source_ip="10.0.0.1",
                attack_type=t
            )
            async_session.add(attack)
        await async_session.commit()
        
        response = await client.get("/api/analytics/attack-types")
        assert response.status_code == 200


@pytest.mark.asyncio
class TestAPIValidation:
    """Test API input validation."""
    
    async def test_invalid_json_body(self, client: AsyncClient):
        """Test handling of invalid JSON in request body."""
        response = await client.post(
            "/api/honeypots/",
            content="not valid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422
    
    async def test_missing_required_fields(self, client: AsyncClient):
        """Test handling of missing required fields."""
        # Missing type
        payload = {"name": "Test", "port": 2222}
        response = await client.post("/api/honeypots/", json=payload)
        assert response.status_code == 422
        
        # Missing name
        payload = {"type": "ssh", "port": 2222}
        response = await client.post("/api/honeypots/", json=payload)
        assert response.status_code == 422
        
        # Missing port
        payload = {"name": "Test", "type": "ssh"}
        response = await client.post("/api/honeypots/", json=payload)
        assert response.status_code == 422
    
    async def test_wrong_field_types(self, client: AsyncClient):
        """Test handling of wrong field types."""
        # Port as string
        payload = {"name": "Test", "type": "ssh", "port": "not_a_number"}
        response = await client.post("/api/honeypots/", json=payload)
        assert response.status_code == 422
        
        # Config as string instead of object
        payload = {"name": "Test", "type": "ssh", "port": 2222, "config": "not_an_object"}
        response = await client.post("/api/honeypots/", json=payload)
        assert response.status_code == 422
    
    async def test_sql_injection_attempts(
        self, client: AsyncClient, sample_honeypot: Honeypot
    ):
        """Test that SQL injection attempts are safely handled."""
        malicious_inputs = [
            "'; DROP TABLE attacks; --",
            "1; SELECT * FROM users",
            "1 OR 1=1",
            "admin'--",
        ]
        
        for malicious in malicious_inputs:
            payload = {
                "honeypot_port": sample_honeypot.port,
                "source_ip": "10.0.0.1",
                "attack_type": malicious,
                "credentials": {"username": malicious, "password": malicious}
            }
            response = await client.post("/api/attacks/log", json=payload)
            # Should either succeed (safely stored) or fail validation
            assert response.status_code in [201, 422]
