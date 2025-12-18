"""Tests for honeypots router endpoints."""
import pytest
from httpx import AsyncClient
from unittest.mock import patch, AsyncMock
from uuid import uuid4

from app.models import Honeypot, HoneypotType, HoneypotStatus


@pytest.mark.asyncio
class TestHoneypotsRouter:
    """Test cases for /api/honeypots endpoints."""
    
    async def test_list_honeypots_empty(self, client: AsyncClient):
        """Test listing honeypots when none exist."""
        response = await client.get("/api/honeypots/")
        assert response.status_code == 200
        data = response.json()
        assert data["honeypots"] == []
        assert data["total"] == 0

    async def test_list_honeypots(self, client: AsyncClient, sample_honeypot: Honeypot):
        """Test listing honeypots."""
        response = await client.get("/api/honeypots/")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert len(data["honeypots"]) == 1
        assert data["honeypots"][0]["name"] == "Test Telnet Honeypot"
        assert data["honeypots"][0]["type"] == "telnet"
        assert data["honeypots"][0]["port"] == 2323
        assert data["honeypots"][0]["status"] == "stopped"
    
    async def test_get_honeypot_by_id(self, client: AsyncClient, sample_honeypot: Honeypot):
        """Test getting a specific honeypot by ID."""
        response = await client.get(f"/api/honeypots/{sample_honeypot.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(sample_honeypot.id)
        assert data["name"] == "Test Telnet Honeypot"
        assert data["type"] == "telnet"
    
    async def test_get_honeypot_not_found(self, client: AsyncClient):
        """Test getting a non-existent honeypot."""
        fake_id = uuid4()
        response = await client.get(f"/api/honeypots/{fake_id}")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    
    @pytest.mark.parametrize("honeypot_type,port", [
        ("telnet", 2323),
        ("ssh", 2222),
        ("http_camera", 8080),
        ("mqtt", 1883),
        ("ftp", 2121),
    ])
    async def test_create_honeypot(self, client: AsyncClient, honeypot_type: str, port: int):
        """Test creating honeypots of different types."""
        payload = {
            "name": f"Test {honeypot_type} Honeypot",
            "type": honeypot_type,
            "port": port,
            "config": {"test": "value"}
        }
        response = await client.post("/api/honeypots/?auto_start=false", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == payload["name"]
        assert data["type"] == honeypot_type
        assert data["port"] == port
        assert data["status"] == "stopped"
        assert "id" in data
    
    async def test_create_honeypot_invalid_type(self, client: AsyncClient):
        """Test creating honeypot with invalid type."""
        payload = {
            "name": "Invalid Honeypot",
            "type": "invalid_type",
            "port": 9999
        }
        response = await client.post("/api/honeypots/", json=payload)
        assert response.status_code == 422  # Validation error
    
    async def test_create_honeypot_invalid_port(self, client: AsyncClient):
        """Test creating honeypot with invalid port."""
        payload = {
            "name": "Invalid Port Honeypot",
            "type": "telnet",
            "port": 70000  # Port out of range
        }
        response = await client.post("/api/honeypots/", json=payload)
        assert response.status_code == 422
    
    async def test_create_honeypot_missing_name(self, client: AsyncClient):
        """Test creating honeypot without name."""
        payload = {
            "type": "telnet",
            "port": 2323
        }
        response = await client.post("/api/honeypots/", json=payload)
        assert response.status_code == 422
    
    async def test_update_honeypot(self, client: AsyncClient, sample_honeypot: Honeypot):
        """Test updating a honeypot."""
        payload = {
            "name": "Updated Honeypot Name",
            "config": {"updated": "config"}
        }
        response = await client.patch(f"/api/honeypots/{sample_honeypot.id}", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Honeypot Name"
        assert data["config"]["updated"] == "config"
    
    async def test_update_honeypot_not_found(self, client: AsyncClient):
        """Test updating a non-existent honeypot."""
        fake_id = uuid4()
        payload = {"name": "Updated Name"}
        response = await client.patch(f"/api/honeypots/{fake_id}", json=payload)
        assert response.status_code == 404
    
    async def test_delete_honeypot(self, client: AsyncClient, sample_honeypot: Honeypot):
        """Test deleting a honeypot."""
        response = await client.delete(f"/api/honeypots/{sample_honeypot.id}")
        assert response.status_code == 200
        assert "deleted successfully" in response.json()["message"].lower()
        
        # Verify it's deleted
        get_response = await client.get(f"/api/honeypots/{sample_honeypot.id}")
        assert get_response.status_code == 404
    
    async def test_delete_honeypot_not_found(self, client: AsyncClient):
        """Test deleting a non-existent honeypot."""
        fake_id = uuid4()
        response = await client.delete(f"/api/honeypots/{fake_id}")
        assert response.status_code == 404
    
    @patch("app.routers.honeypots.DockerManager")
    async def test_start_honeypot(self, mock_docker_manager, client: AsyncClient, sample_honeypot: Honeypot):
        """Test starting a honeypot."""
        # Mock DockerManager
        mock_instance = AsyncMock()
        mock_instance.start_honeypot = AsyncMock(return_value={
            "container_id": "test123",
            "short_id": "test123",
            "ip_address": "172.18.0.5",
            "status": "running"
        })
        mock_docker_manager.return_value = mock_instance

        response = await client.post(f"/api/honeypots/{sample_honeypot.id}/start")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "running"
        assert data["container_id"] == "test123"

    @patch("app.routers.honeypots.DockerManager")
    async def test_stop_honeypot(self, mock_docker_manager, client: AsyncClient, sample_honeypot: Honeypot):
        """Test stopping a honeypot."""
        # Set honeypot to running state first
        sample_honeypot.status = HoneypotStatus.RUNNING
        sample_honeypot.container_id = "test123"

        # Mock DockerManager
        mock_instance = AsyncMock()
        mock_instance.stop_honeypot = AsyncMock(return_value=True)
        mock_docker_manager.return_value = mock_instance

        response = await client.post(f"/api/honeypots/{sample_honeypot.id}/stop")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "stopped"

    @patch("app.routers.honeypots.DockerManager")
    async def test_get_honeypot_logs(self, mock_docker_manager, client: AsyncClient, sample_honeypot: Honeypot):
        """Test getting honeypot container logs."""
        sample_honeypot.container_id = "test123"

        # Mock DockerManager
        mock_instance = AsyncMock()
        mock_instance.get_container_logs = AsyncMock(return_value="Test log output\nLine 2\nLine 3")
        mock_docker_manager.return_value = mock_instance

        response = await client.get(f"/api/honeypots/{sample_honeypot.id}/logs")
        assert response.status_code == 200
        data = response.json()
        assert "logs" in data
        assert "Test log output" in data["logs"]

    async def test_get_honeypot_logs_no_container(self, client: AsyncClient, sample_honeypot: Honeypot):
        """Test getting logs when honeypot has no container."""
        response = await client.get(f"/api/honeypots/{sample_honeypot.id}/logs")
        assert response.status_code == 200
        data = response.json()
        assert data["logs"] == ""
        assert "No container running" in data["message"]

