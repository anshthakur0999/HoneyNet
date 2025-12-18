"""Tests for analytics router endpoints."""
import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta

from app.models import Honeypot, AttackEvent, HoneypotStatus


@pytest.mark.asyncio
class TestAnalyticsRouter:
    """Test cases for /api/analytics endpoints."""
    
    async def test_get_dashboard_summary_empty(self, client: AsyncClient):
        """Test getting dashboard summary with no data."""
        response = await client.get("/api/analytics/summary")
        assert response.status_code == 200
        data = response.json()
        # DashboardStats schema fields
        assert data["active_honeypots"] == 0
        assert data["total_attacks_today"] == 0
        assert data["total_attacks_all"] == 0
        assert data["unique_attackers_today"] == 0
        assert data["unique_attackers_all"] == 0

    async def test_get_dashboard_summary(self, client: AsyncClient, async_session, sample_honeypot: Honeypot):
        """Test getting dashboard summary with data."""
        # Set honeypot to running
        sample_honeypot.status = HoneypotStatus.RUNNING

        # Create attacks from different IPs (today)
        for i in range(5):
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                source_ip=f"192.168.1.{i}",
                attack_type="brute_force"
            )
            async_session.add(attack)
        await async_session.commit()

        response = await client.get("/api/analytics/summary")
        assert response.status_code == 200
        data = response.json()
        assert data["active_honeypots"] == 1
        assert data["total_attacks_today"] == 5
        assert data["total_attacks_all"] == 5
        assert data["unique_attackers_today"] == 5
        assert data["unique_attackers_all"] == 5
        assert "top_attack_types" in data
        assert "attacks_by_hour" in data
    
    async def test_get_attacks_over_time(self, client: AsyncClient, async_session, sample_honeypot: Honeypot):
        """Test getting attacks over time."""
        # Create attacks at different times
        now = datetime.utcnow()
        for i in range(10):
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                source_ip="192.168.1.1",
                attack_type="test",
                timestamp=now - timedelta(hours=i)
            )
            async_session.add(attack)
        await async_session.commit()

        response = await client.get("/api/analytics/attacks-over-time?days=7")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "days" in data
        assert data["days"] == 7
        assert isinstance(data["data"], list)
        assert len(data["data"]) > 0

    @pytest.mark.parametrize("days", [7, 14, 30])
    async def test_get_attacks_over_time_periods(self, client: AsyncClient, days: int):
        """Test getting attacks over time with different day ranges."""
        response = await client.get(f"/api/analytics/attacks-over-time?days={days}")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert data["days"] == days
        assert isinstance(data["data"], list)
    
    async def test_get_geo_distribution(self, client: AsyncClient, async_session, sample_honeypot: Honeypot):
        """Test getting geographic distribution of attacks."""
        # Create attacks with geo locations
        geo_data = [
            {"country": "United States", "country_code": "US", "city": "New York", "lat": 40.7128, "lng": -74.0060},
            {"country": "United States", "country_code": "US", "city": "Los Angeles", "lat": 34.0522, "lng": -118.2437},
            {"country": "China", "country_code": "CN", "city": "Beijing", "lat": 39.9042, "lng": 116.4074},
        ]
        
        for i, geo in enumerate(geo_data):
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                source_ip=f"1.1.1.{i}",
                attack_type="test",
                geo_location=geo
            )
            async_session.add(attack)
        await async_session.commit()
        
        response = await client.get("/api/analytics/geo-distribution")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        # Should have 2 countries
        country_codes = [item["country_code"] for item in data]
        assert "US" in country_codes
        assert "CN" in country_codes
    
    async def test_get_attack_types_distribution(self, client: AsyncClient, async_session, sample_honeypot: Honeypot):
        """Test getting attack types distribution."""
        # Create attacks with different types
        attack_types = ["brute_force", "brute_force", "exploit", "scan", "scan", "scan"]
        for attack_type in attack_types:
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                source_ip="1.1.1.1",
                attack_type=attack_type
            )
            async_session.add(attack)
        await async_session.commit()

        response = await client.get("/api/analytics/attack-types")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "days" in data
        attack_type_list = data["data"]
        assert isinstance(attack_type_list, list)
        assert len(attack_type_list) == 3  # 3 unique types

        # Find scan type (should have highest count) - API returns "type" not "attack_type"
        scan_data = next((item for item in attack_type_list if item["type"] == "scan"), None)
        assert scan_data is not None
        assert scan_data["count"] == 3
    
    async def test_get_credentials_tried(self, client: AsyncClient, async_session, sample_honeypot: Honeypot):
        """Test getting most tried credentials."""
        # Create attacks with credentials
        credentials_list = [
            {"username": "admin", "password": "admin"},
            {"username": "admin", "password": "admin"},
            {"username": "root", "password": "toor"},
            {"username": "admin", "password": "password"},
        ]

        for creds in credentials_list:
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                source_ip="1.1.1.1",
                attack_type="brute_force",
                credentials=creds
            )
            async_session.add(attack)
        await async_session.commit()

        response = await client.get("/api/analytics/credentials-tried?limit=10")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        creds_list = data["data"]
        assert isinstance(creds_list, list)
        assert len(creds_list) > 0
        # admin:admin should be the most common
        assert creds_list[0]["username"] == "admin"
        assert creds_list[0]["count"] == 2

    async def test_get_honeypot_activity(self, client: AsyncClient, async_session, sample_honeypot: Honeypot):
        """Test getting honeypot activity statistics."""
        # Create attacks for the honeypot
        for i in range(5):
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                source_ip=f"1.1.1.{i}",
                attack_type="test"
            )
            async_session.add(attack)
        await async_session.commit()

        response = await client.get("/api/analytics/honeypot-activity")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "days" in data
        activity_list = data["data"]
        assert isinstance(activity_list, list)
        assert len(activity_list) == 1
        assert activity_list[0]["name"] == "Test Telnet Honeypot"
        assert activity_list[0]["attack_count"] == 5

    async def test_get_threat_landscape(self, client: AsyncClient, async_session, sample_honeypot: Honeypot):
        """Test getting threat landscape overview."""
        # Create various attacks
        now = datetime.utcnow()
        for i in range(3):
            attack = AttackEvent(
                honeypot_id=sample_honeypot.id,
                source_ip=f"192.168.1.{i}",
                attack_type="brute_force",
                timestamp=now - timedelta(hours=i)
            )
            async_session.add(attack)
        await async_session.commit()

        response = await client.get("/api/analytics/threat-landscape")
        assert response.status_code == 200
        data = response.json()
        # Actual API response fields
        assert "today_attacks" in data
        assert "yesterday_attacks" in data
        assert "change_percent" in data
        assert "trend" in data
        assert "high_threat_attackers" in data
        assert data["today_attacks"] == 3

    async def test_analytics_with_date_range(self, client: AsyncClient, async_session, sample_honeypot: Honeypot):
        """Test analytics endpoints with date range filters."""
        # Create attacks at different times
        now = datetime.utcnow()
        old_attack = AttackEvent(
            honeypot_id=sample_honeypot.id,
            source_ip="1.1.1.1",
            attack_type="test",
            timestamp=now - timedelta(days=10)
        )
        recent_attack = AttackEvent(
            honeypot_id=sample_honeypot.id,
            source_ip="2.2.2.2",
            attack_type="test",
            timestamp=now - timedelta(hours=1)
        )
        async_session.add_all([old_attack, recent_attack])
        await async_session.commit()

        # Query with date range (last 7 days)
        start_date = (now - timedelta(days=7)).isoformat()
        end_date = now.isoformat()

        response = await client.get(
            f"/api/analytics/attacks-over-time?start_date={start_date}&end_date={end_date}"
        )
        assert response.status_code == 200
        # Should only include recent attack

