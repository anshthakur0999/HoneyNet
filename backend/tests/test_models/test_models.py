"""Tests for database models."""
import pytest
from datetime import datetime
from sqlalchemy import select

from app.models import Honeypot, AttackEvent, AttackerProfile, SystemLog, HoneypotType, HoneypotStatus


@pytest.mark.asyncio
class TestHoneypotModel:
    """Test cases for Honeypot model."""
    
    async def test_create_honeypot(self, async_session):
        """Test creating a honeypot."""
        honeypot = Honeypot(
            name="Test Honeypot",
            type=HoneypotType.TELNET,
            port=2323,
            internal_port=2323,
            status=HoneypotStatus.STOPPED
        )
        async_session.add(honeypot)
        await async_session.commit()
        await async_session.refresh(honeypot)

        assert honeypot.id is not None
        assert honeypot.name == "Test Honeypot"
        assert honeypot.type == HoneypotType.TELNET
        assert honeypot.port == 2323
        assert honeypot.internal_port == 2323
        assert honeypot.status == HoneypotStatus.STOPPED
        assert honeypot.created_at is not None

    async def test_honeypot_with_config(self, async_session):
        """Test creating honeypot with configuration."""
        config = {"banner": "Welcome", "timeout": 30}
        honeypot = Honeypot(
            name="Test",
            type=HoneypotType.SSH,
            port=2222,
            internal_port=2222,
            status=HoneypotStatus.STOPPED,
            config=config
        )
        async_session.add(honeypot)
        await async_session.commit()
        await async_session.refresh(honeypot)

        assert honeypot.config == config
    
    async def test_honeypot_types(self, async_session):
        """Test all honeypot types."""
        types = [
            HoneypotType.TELNET,
            HoneypotType.SSH,
            HoneypotType.HTTP_CAMERA,
            HoneypotType.MQTT,
            HoneypotType.FTP
        ]

        for hp_type in types:
            honeypot = Honeypot(
                name=f"Test {hp_type.value}",
                type=hp_type,
                port=8000,
                internal_port=8000,
                status=HoneypotStatus.STOPPED
            )
            async_session.add(honeypot)

        await async_session.commit()

        query = select(Honeypot)
        result = await async_session.execute(query)
        honeypots = result.scalars().all()

        assert len(honeypots) == 5

    async def test_honeypot_statuses(self, async_session):
        """Test all honeypot statuses."""
        statuses = [
            HoneypotStatus.STOPPED,
            HoneypotStatus.STARTING,
            HoneypotStatus.RUNNING,
            HoneypotStatus.STOPPING,
            HoneypotStatus.ERROR
        ]

        for status in statuses:
            honeypot = Honeypot(
                name=f"Test {status.value}",
                type=HoneypotType.TELNET,
                port=2323,
                internal_port=2323,
                status=status
            )
            async_session.add(honeypot)

        await async_session.commit()

        query = select(Honeypot)
        result = await async_session.execute(query)
        honeypots = result.scalars().all()

        assert len(honeypots) == 5


@pytest.mark.asyncio
class TestAttackEventModel:
    """Test cases for AttackEvent model."""
    
    async def test_create_attack_event(self, async_session, sample_honeypot: Honeypot):
        """Test creating an attack event."""
        attack = AttackEvent(
            honeypot_id=sample_honeypot.id,
            source_ip="192.168.1.100",
            source_port=54321,
            attack_type="brute_force",
            protocol="telnet"
        )
        async_session.add(attack)
        await async_session.commit()
        await async_session.refresh(attack)
        
        assert attack.id is not None
        assert attack.honeypot_id == sample_honeypot.id
        assert attack.source_ip == "192.168.1.100"
        assert attack.timestamp is not None
    
    async def test_attack_event_with_credentials(self, async_session, sample_honeypot: Honeypot):
        """Test attack event with credentials."""
        credentials = {"username": "admin", "password": "password123"}
        attack = AttackEvent(
            honeypot_id=sample_honeypot.id,
            source_ip="10.0.0.1",
            attack_type="brute_force",
            credentials=credentials
        )
        async_session.add(attack)
        await async_session.commit()
        await async_session.refresh(attack)
        
        assert attack.credentials == credentials
    
    async def test_attack_event_with_geo_location(self, async_session, sample_honeypot: Honeypot):
        """Test attack event with geo location."""
        geo = {
            "country": "United States",
            "country_code": "US",
            "city": "New York",
            "lat": 40.7128,
            "lng": -74.0060
        }
        attack = AttackEvent(
            honeypot_id=sample_honeypot.id,
            source_ip="8.8.8.8",
            attack_type="scan",
            geo_location=geo
        )
        async_session.add(attack)
        await async_session.commit()
        await async_session.refresh(attack)
        
        assert attack.geo_location == geo
    
    async def test_attack_event_cascade_delete(self, async_session, sample_honeypot: Honeypot):
        """Test that attacks are deleted when honeypot is deleted."""
        # Create attack
        attack = AttackEvent(
            honeypot_id=sample_honeypot.id,
            source_ip="1.1.1.1",
            attack_type="test"
        )
        async_session.add(attack)
        await async_session.commit()
        attack_id = attack.id
        
        # Delete honeypot
        await async_session.delete(sample_honeypot)
        await async_session.commit()
        
        # Check attack is also deleted
        query = select(AttackEvent).where(AttackEvent.id == attack_id)
        result = await async_session.execute(query)
        deleted_attack = result.scalar_one_or_none()
        
        assert deleted_attack is None


@pytest.mark.asyncio
class TestAttackerProfileModel:
    """Test cases for AttackerProfile model."""

    async def test_create_attacker_profile(self, async_session):
        """Test creating an attacker profile."""
        profile = AttackerProfile(
            ip_address="203.0.113.100",
            total_attacks=50,
            unique_honeypots_targeted=3,
            threat_score=75.0,
            attack_types=["brute_force", "exploit"]
        )
        async_session.add(profile)
        await async_session.commit()
        await async_session.refresh(profile)

        assert profile.id is not None
        assert profile.ip_address == "203.0.113.100"
        assert profile.total_attacks == 50
        assert profile.threat_score == 75.0
        assert profile.first_seen is not None
        assert profile.last_seen is not None

    async def test_attacker_profile_with_credentials(self, async_session):
        """Test attacker profile with credentials tried."""
        credentials = ["admin:admin", "root:toor", "user:password"]
        profile = AttackerProfile(
            ip_address="10.0.0.1",
            total_attacks=10,
            unique_honeypots_targeted=1,
            threat_score=25.0,
            credentials_tried=credentials
        )
        async_session.add(profile)
        await async_session.commit()
        await async_session.refresh(profile)

        assert profile.credentials_tried == credentials

    async def test_attacker_profile_unique_ip(self, async_session):
        """Test that IP address must be unique."""
        profile1 = AttackerProfile(
            ip_address="1.1.1.1",
            total_attacks=1,
            unique_honeypots_targeted=1,
            threat_score=10.0
        )
        async_session.add(profile1)
        await async_session.commit()

        # Try to create another profile with same IP
        profile2 = AttackerProfile(
            ip_address="1.1.1.1",
            total_attacks=2,
            unique_honeypots_targeted=1,
            threat_score=20.0
        )
        async_session.add(profile2)

        with pytest.raises(Exception):  # Should raise integrity error
            await async_session.commit()


@pytest.mark.asyncio
class TestSystemLogModel:
    """Test cases for SystemLog model."""

    async def test_create_system_log(self, async_session):
        """Test creating a system log entry."""
        log = SystemLog(
            level="INFO",
            message="Test log message",
            source="test_module"
        )
        async_session.add(log)
        await async_session.commit()
        await async_session.refresh(log)

        assert log.id is not None
        assert log.level == "INFO"
        assert log.message == "Test log message"
        assert log.source == "test_module"
        assert log.timestamp is not None

    async def test_system_log_with_details(self, async_session):
        """Test system log with additional details."""
        details = {"error_code": 500, "stack_trace": "..."}
        log = SystemLog(
            level="ERROR",
            message="An error occurred",
            source="error_handler",
            details=details
        )
        async_session.add(log)
        await async_session.commit()
        await async_session.refresh(log)

        assert log.details == details

    @pytest.mark.parametrize("level", ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
    async def test_system_log_levels(self, async_session, level: str):
        """Test different log levels."""
        log = SystemLog(
            level=level,
            message=f"Test {level} message",
            source="test"
        )
        async_session.add(log)
        await async_session.commit()
        await async_session.refresh(log)

        assert log.level == level

