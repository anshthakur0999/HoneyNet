"""Tests for Docker manager service."""
import pytest
from unittest.mock import Mock, patch, MagicMock
from docker.errors import DockerException, NotFound, APIError

from app.services.docker_manager import DockerManager, HONEYPOT_IMAGES, HONEYPOT_INTERNAL_PORTS
from app.models import Honeypot, HoneypotType


@pytest.mark.asyncio
class TestDockerManager:
    """Test cases for DockerManager service."""
    
    def test_init_success(self, mock_docker_client):
        """Test successful Docker client initialization."""
        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()
            assert manager.client is not None
            mock_docker_client.ping.assert_called_once()
    
    def test_init_failure(self):
        """Test Docker client initialization failure."""
        with patch("app.services.docker_manager.docker.from_env", side_effect=DockerException("Docker not available")):
            manager = DockerManager()
            assert manager.client is None
    
    def test_get_image_name(self, mock_docker_client):
        """Test getting Docker image name for honeypot type."""
        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()
            
            assert manager._get_image_name(HoneypotType.TELNET) == "honeypot-telnet"
            assert manager._get_image_name(HoneypotType.SSH) == "honeypot-ssh"
            assert manager._get_image_name(HoneypotType.HTTP_CAMERA) == "honeypot-http-camera"
    
    async def test_start_honeypot_success(self, mock_docker_client, sample_honeypot: Honeypot):
        """Test successfully starting a honeypot container."""
        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()
            
            result = await manager.start_honeypot(sample_honeypot)
            
            assert result["container_id"] == "test_container_id_123456"
            assert result["short_id"] == "test123456"
            assert result["status"] == "running"
            assert result["ip_address"] == "172.18.0.5"
            
            # Verify container.run was called
            mock_docker_client.containers.run.assert_called_once()
    
    async def test_start_honeypot_no_client(self, sample_honeypot: Honeypot):
        """Test starting honeypot when Docker client is not available."""
        with patch("app.services.docker_manager.docker.from_env", side_effect=DockerException("Docker not available")):
            manager = DockerManager()
            
            with pytest.raises(DockerException, match="Docker client not available"):
                await manager.start_honeypot(sample_honeypot)
    
    async def test_start_honeypot_image_not_found(self, mock_docker_client, sample_honeypot: Honeypot):
        """Test starting honeypot when image doesn't exist."""
        mock_docker_client.images.get.side_effect = NotFound("Image not found")
        
        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()
            
            with pytest.raises(DockerException, match="Image .* not found"):
                await manager.start_honeypot(sample_honeypot)
    
    async def test_start_honeypot_removes_existing_container(self, mock_docker_client, sample_honeypot: Honeypot):
        """Test that existing container is removed before starting new one."""
        old_container = Mock()
        old_container.remove = Mock()
        
        # First call returns old container, second raises NotFound
        mock_docker_client.containers.get.side_effect = [old_container, NotFound("Not found")]
        
        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()
            await manager.start_honeypot(sample_honeypot)
            
            old_container.remove.assert_called_once_with(force=True)
    
    async def test_start_honeypot_with_custom_config(self, mock_docker_client, sample_honeypot: Honeypot):
        """Test starting honeypot with custom configuration."""
        sample_honeypot.config = {"banner": "Custom Banner", "timeout": "30"}
        
        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()
            await manager.start_honeypot(sample_honeypot)
            
            # Verify custom config was passed to container
            call_args = mock_docker_client.containers.run.call_args
            env_vars = call_args[1]["environment"]
            assert "HONEYPOT_BANNER" in env_vars
            assert env_vars["HONEYPOT_BANNER"] == "Custom Banner"
    
    async def test_stop_honeypot_success(self, mock_docker_client):
        """Test successfully stopping a honeypot container."""
        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()
            
            result = await manager.stop_honeypot("test_container_id")
            
            assert result is True
            mock_docker_client.containers.get.assert_called_once_with("test_container_id")
    
    async def test_stop_honeypot_not_found(self, mock_docker_client):
        """Test stopping a container that doesn't exist."""
        mock_docker_client.containers.get.side_effect = NotFound("Container not found")
        
        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()
            
            result = await manager.stop_honeypot("nonexistent_id")
            assert result is True  # Should return True even if not found
    
    async def test_stop_honeypot_api_error(self, mock_docker_client):
        """Test stopping container with API error."""
        mock_docker_client.containers.get.side_effect = APIError("API Error")
        
        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()
            
            with pytest.raises(DockerException, match="Failed to stop container"):
                await manager.stop_honeypot("test_id")
    
    async def test_get_container_status(self, mock_docker_client):
        """Test getting container status."""
        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()
            
            status = await manager.get_container_status("test_container_id")
            assert status == "running"
    
    async def test_get_container_status_not_found(self, mock_docker_client):
        """Test getting status of non-existent container."""
        mock_docker_client.containers.get.side_effect = NotFound("Not found")
        
        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()
            
            status = await manager.get_container_status("nonexistent_id")
            assert status is None
    
    async def test_get_container_logs(self, mock_docker_client):
        """Test getting container logs."""
        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()

            logs = await manager.get_container_logs("test_container_id", lines=50)
            assert logs == "Test log output"

    async def test_get_container_logs_not_found(self, mock_docker_client):
        """Test getting logs from non-existent container."""
        mock_docker_client.containers.get.side_effect = NotFound("Not found")

        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()

            with pytest.raises(DockerException, match="Container not found"):
                await manager.get_container_logs("nonexistent_id")

    async def test_list_honeypot_containers(self, mock_docker_client):
        """Test listing all honeypot containers."""
        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()

            containers = await manager.list_honeypot_containers()

            assert len(containers) == 1
            assert containers[0]["id"] == "test_container_id_123456"
            assert containers[0]["status"] == "running"
            assert containers[0]["honeypot_type"] == "telnet"

    async def test_list_honeypot_containers_no_client(self):
        """Test listing containers when Docker client is not available."""
        with patch("app.services.docker_manager.docker.from_env", side_effect=DockerException("Docker not available")):
            manager = DockerManager()

            containers = await manager.list_honeypot_containers()
            assert containers == []

    async def test_cleanup_orphaned_containers(self, mock_docker_client):
        """Test cleaning up orphaned containers."""
        # Create mock exited container
        exited_container = Mock()
        exited_container.id = "exited_123"
        exited_container.short_id = "exited123"
        exited_container.name = "honeypot-old"
        exited_container.status = "exited"
        exited_container.labels = {"honeypot.id": "old-id", "honeypot.type": "telnet"}
        exited_container.remove = Mock()

        mock_docker_client.containers.list.return_value = [exited_container]
        mock_docker_client.containers.get.return_value = exited_container

        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()

            removed = await manager.cleanup_orphaned_containers()

            assert removed == 1
            exited_container.remove.assert_called_once()

    async def test_build_honeypot_image(self, mock_docker_client):
        """Test building a honeypot Docker image."""
        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()

            result = await manager.build_honeypot_image(HoneypotType.TELNET, "/path/to/dockerfile")

            assert result is True
            mock_docker_client.images.build.assert_called_once()

    async def test_build_honeypot_image_failure(self, mock_docker_client):
        """Test building image with failure."""
        mock_docker_client.images.build.side_effect = Exception("Build failed")

        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()

            with pytest.raises(DockerException, match="Failed to build image"):
                await manager.build_honeypot_image(HoneypotType.TELNET, "/path/to/dockerfile")

    def test_check_docker_available(self, mock_docker_client):
        """Test checking if Docker is available."""
        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()

            assert manager.check_docker_available() is True

    def test_check_docker_not_available(self):
        """Test checking Docker when not available."""
        with patch("app.services.docker_manager.docker.from_env", side_effect=DockerException("Docker not available")):
            manager = DockerManager()

            assert manager.check_docker_available() is False

    @pytest.mark.parametrize("honeypot_type,expected_port", [
        (HoneypotType.TELNET, 2323),
        (HoneypotType.SSH, 2222),
        (HoneypotType.HTTP_CAMERA, 8080),
        (HoneypotType.MQTT, 1883),
        (HoneypotType.FTP, 2121),
    ])
    async def test_start_honeypot_correct_ports(self, mock_docker_client, sample_honeypot: Honeypot, honeypot_type, expected_port):
        """Test that correct internal ports are used for different honeypot types."""
        sample_honeypot.type = honeypot_type

        with patch("app.services.docker_manager.docker.from_env", return_value=mock_docker_client):
            manager = DockerManager()
            await manager.start_honeypot(sample_honeypot)

            call_args = mock_docker_client.containers.run.call_args
            ports = call_args[1]["ports"]
            assert f"{expected_port}/tcp" in ports

