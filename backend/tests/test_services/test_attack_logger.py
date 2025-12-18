"""Tests for attack logger service."""
import pytest
from datetime import datetime
from sqlalchemy import select

from app.services.attack_logger import AttackLogger
from app.models import AttackEvent, AttackerProfile, Honeypot


@pytest.mark.asyncio
class TestAttackLogger:
    """Test cases for AttackLogger service."""
    
    async def test_log_attack_basic(self, async_session, sample_honeypot: Honeypot):
        """Test logging a basic attack event."""
        logger = AttackLogger(async_session)
        
        attack = await logger.log_attack(
            honeypot_id=sample_honeypot.id,
            source_ip="203.0.113.45",
            attack_type="brute_force",
            source_port=12345,
            protocol="ssh"
        )
        
        assert attack.id is not None
        assert attack.source_ip == "203.0.113.45"
        assert attack.attack_type == "brute_force"
        assert attack.source_port == 12345
        assert attack.protocol == "ssh"
        assert attack.honeypot_id == sample_honeypot.id
    
    async def test_log_attack_with_credentials(self, async_session, sample_honeypot: Honeypot):
        """Test logging attack with credentials."""
        logger = AttackLogger(async_session)
        
        credentials = {"username": "admin", "password": "password123"}
        attack = await logger.log_attack(
            honeypot_id=sample_honeypot.id,
            source_ip="10.0.0.1",
            attack_type="brute_force",
            credentials=credentials
        )
        
        assert attack.credentials == credentials
    
    async def test_log_attack_with_command(self, async_session, sample_honeypot: Honeypot):
        """Test logging attack with command."""
        logger = AttackLogger(async_session)
        
        attack = await logger.log_attack(
            honeypot_id=sample_honeypot.id,
            source_ip="10.0.0.1",
            attack_type="command_execution",
            command="cat /etc/passwd"
        )
        
        assert attack.command == "cat /etc/passwd"
    
    async def test_log_attack_creates_attacker_profile(self, async_session, sample_honeypot: Honeypot):
        """Test that logging attack creates attacker profile."""
        logger = AttackLogger(async_session)
        
        await logger.log_attack(
            honeypot_id=sample_honeypot.id,
            source_ip="203.0.113.100",
            attack_type="brute_force"
        )
        
        # Check that attacker profile was created
        query = select(AttackerProfile).where(AttackerProfile.ip_address == "203.0.113.100")
        result = await async_session.execute(query)
        profile = result.scalar_one_or_none()
        
        assert profile is not None
        assert profile.ip_address == "203.0.113.100"
        assert profile.total_attacks == 1
        assert "brute_force" in profile.attack_types
    
    async def test_log_attack_updates_existing_profile(self, async_session, sample_honeypot: Honeypot):
        """Test that logging attack updates existing attacker profile."""
        logger = AttackLogger(async_session)
        
        # Log first attack
        await logger.log_attack(
            honeypot_id=sample_honeypot.id,
            source_ip="10.0.0.1",
            attack_type="brute_force"
        )
        
        # Log second attack from same IP
        await logger.log_attack(
            honeypot_id=sample_honeypot.id,
            source_ip="10.0.0.1",
            attack_type="exploit"
        )
        
        # Check profile was updated
        query = select(AttackerProfile).where(AttackerProfile.ip_address == "10.0.0.1")
        result = await async_session.execute(query)
        profile = result.scalar_one_or_none()
        
        assert profile is not None
        assert profile.total_attacks == 2
        assert "brute_force" in profile.attack_types
        assert "exploit" in profile.attack_types
    
    async def test_is_private_ip(self, async_session):
        """Test private IP detection."""
        logger = AttackLogger(async_session)
        
        # Private IPs
        assert logger._is_private_ip("10.0.0.1") is True
        assert logger._is_private_ip("172.16.0.1") is True
        assert logger._is_private_ip("172.31.255.255") is True
        assert logger._is_private_ip("192.168.1.1") is True
        assert logger._is_private_ip("127.0.0.1") is True
        
        # Public IPs
        assert logger._is_private_ip("8.8.8.8") is False
        assert logger._is_private_ip("203.0.113.1") is False
        assert logger._is_private_ip("1.1.1.1") is False
    
    async def test_get_geo_location_private_ip(self, async_session):
        """Test geolocation for private IP."""
        logger = AttackLogger(async_session)
        
        geo = await logger._get_geo_location("192.168.1.1")
        
        assert geo is not None
        assert geo["country"] == "Local"
        assert geo["country_code"] == "LO"
    
    async def test_get_geo_location_public_ip(self, async_session):
        """Test geolocation for public IP (placeholder)."""
        logger = AttackLogger(async_session)

        geo = await logger._get_geo_location("8.8.8.8")

        assert geo is not None
        # In development, returns Unknown
        assert geo["country"] == "Unknown"

    async def test_calculate_threat_score_low(self, async_session):
        """Test threat score calculation for low-threat attacker."""
        logger = AttackLogger(async_session)

        profile = AttackerProfile(
            ip_address="1.1.1.1",
            total_attacks=3,
            unique_honeypots_targeted=1,
            attack_types=["scan"],
            credentials_tried=[]
        )

        score = logger._calculate_threat_score(profile)
        assert 0 <= score <= 100
        assert score < 30  # Low threat

    async def test_calculate_threat_score_high(self, async_session):
        """Test threat score calculation for high-threat attacker."""
        logger = AttackLogger(async_session)

        profile = AttackerProfile(
            ip_address="1.1.1.1",
            total_attacks=150,
            unique_honeypots_targeted=6,
            attack_types=["brute_force", "exploit", "scan", "malware", "ddos"],
            credentials_tried=[f"user{i}:pass{i}" for i in range(60)]
        )

        score = logger._calculate_threat_score(profile)
        assert score >= 80  # High threat
        assert score <= 100

    async def test_update_attacker_profile_credentials(self, async_session, sample_honeypot: Honeypot):
        """Test that credentials are tracked in attacker profile."""
        logger = AttackLogger(async_session)

        # Log attacks with different credentials
        await logger.log_attack(
            honeypot_id=sample_honeypot.id,
            source_ip="10.0.0.1",
            attack_type="brute_force",
            credentials={"username": "admin", "password": "admin"}
        )

        await logger.log_attack(
            honeypot_id=sample_honeypot.id,
            source_ip="10.0.0.1",
            attack_type="brute_force",
            credentials={"username": "root", "password": "toor"}
        )

        # Check profile
        query = select(AttackerProfile).where(AttackerProfile.ip_address == "10.0.0.1")
        result = await async_session.execute(query)
        profile = result.scalar_one_or_none()

        assert profile is not None
        assert len(profile.credentials_tried) == 2
        assert "admin:admin" in profile.credentials_tried
        assert "root:toor" in profile.credentials_tried

    async def test_update_attacker_profile_no_duplicate_credentials(self, async_session, sample_honeypot: Honeypot):
        """Test that duplicate credentials are not added."""
        logger = AttackLogger(async_session)

        # Log same credentials twice
        for _ in range(2):
            await logger.log_attack(
                honeypot_id=sample_honeypot.id,
                source_ip="10.0.0.1",
                attack_type="brute_force",
                credentials={"username": "admin", "password": "admin"}
            )

        # Check profile
        query = select(AttackerProfile).where(AttackerProfile.ip_address == "10.0.0.1")
        result = await async_session.execute(query)
        profile = result.scalar_one_or_none()

        assert profile is not None
        assert len(profile.credentials_tried) == 1
        assert profile.total_attacks == 2

