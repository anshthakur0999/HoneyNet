"""Shared pytest fixtures for backend tests."""
import asyncio
import pytest
from typing import AsyncGenerator, Generator
from unittest.mock import Mock, AsyncMock
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool
from httpx import AsyncClient
import docker

from app.database import Base, get_db
from app.main import app
from app.models import Honeypot, AttackEvent, AttackerProfile, HoneypotType, HoneypotStatus
from app.config import Settings, get_settings


# Test database URL (in-memory SQLite)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def test_settings() -> Settings:
    """Create test settings."""
    return Settings(
        database_url=TEST_DATABASE_URL,
        redis_url="redis://localhost:6379",
        api_host="0.0.0.0",
        api_port=8000,
        secret_key="test-secret-key",
        docker_host="unix:///var/run/docker.sock",
        honeypot_network="test-network",
        log_level="DEBUG"
    )


@pytest.fixture
async def async_engine():
    """Create async database engine for testing."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await engine.dispose()


@pytest.fixture
async def async_session(async_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create async database session for testing with transaction rollback."""
    async_session_maker = async_sessionmaker(
        async_engine, class_=AsyncSession, expire_on_commit=False
    )
    
    async with async_session_maker() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def client(async_session: AsyncSession, test_settings: Settings) -> AsyncGenerator[AsyncClient, None]:
    """Create test client with database session override."""
    from httpx import ASGITransport

    async def override_get_db():
        yield async_session

    def override_get_settings():
        return test_settings

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test", follow_redirects=True) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
def mock_docker_client():
    """Create mock Docker client."""
    mock_client = Mock(spec=docker.DockerClient)
    mock_client.ping = Mock(return_value=True)
    
    # Mock containers
    mock_containers = Mock()
    mock_client.containers = mock_containers
    
    # Mock container instance
    mock_container = Mock()
    mock_container.id = "test_container_id_123456"
    mock_container.short_id = "test123456"
    mock_container.status = "running"
    mock_container.name = "honeypot-test"
    mock_container.labels = {"honeypot.id": "test-id", "honeypot.type": "telnet"}
    mock_container.attrs = {
        "NetworkSettings": {
            "Networks": {
                "test-network": {"IPAddress": "172.18.0.5"}
            }
        }
    }
    mock_container.logs = Mock(return_value=b"Test log output")
    mock_container.stop = Mock()
    mock_container.remove = Mock()
    mock_container.reload = Mock()
    
    mock_containers.run = Mock(return_value=mock_container)
    mock_containers.get = Mock(return_value=mock_container)
    mock_containers.list = Mock(return_value=[mock_container])
    
    # Mock images
    mock_images = Mock()
    mock_client.images = mock_images
    mock_images.get = Mock(return_value=Mock())
    mock_images.build = Mock(return_value=(Mock(), []))
    
    return mock_client


@pytest.fixture
async def sample_honeypot(async_session: AsyncSession) -> Honeypot:
    """Create a sample honeypot for testing."""
    honeypot = Honeypot(
        name="Test Telnet Honeypot",
        type=HoneypotType.TELNET,
        port=2323,
        internal_port=2323,
        status=HoneypotStatus.STOPPED,
        config={"banner": "Welcome to test server"}
    )
    async_session.add(honeypot)
    await async_session.commit()
    await async_session.refresh(honeypot)
    return honeypot


@pytest.fixture
async def sample_attack_event(async_session: AsyncSession, sample_honeypot: Honeypot) -> AttackEvent:
    """Create a sample attack event for testing."""
    attack = AttackEvent(
        honeypot_id=sample_honeypot.id,
        source_ip="192.168.1.100",
        source_port=54321,
        attack_type="brute_force",
        protocol="telnet",
        credentials={"username": "admin", "password": "password123"},
        geo_location={"country": "Test Country", "city": "Test City"}
    )
    async_session.add(attack)
    await async_session.commit()
    await async_session.refresh(attack)
    return attack

