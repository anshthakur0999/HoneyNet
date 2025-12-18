"""Docker container management for honeypots."""
import logging
import asyncio
import os
from typing import Dict, Any, Optional
import docker
from docker.errors import DockerException, NotFound, APIError

from ..config import get_settings
from ..models import Honeypot, HoneypotType

logger = logging.getLogger(__name__)
settings = get_settings()


# Honeypot image configuration
HONEYPOT_IMAGES = {
    HoneypotType.TELNET: "honeypot-telnet",
    HoneypotType.SSH: "honeypot-ssh",
    HoneypotType.HTTP_CAMERA: "honeypot-http-camera",
    HoneypotType.MQTT: "honeypot-mqtt",
    HoneypotType.FTP: "honeypot-ftp",
    HoneypotType.HTTP_ROUTER: "honeypot-http-router",
    HoneypotType.MYSQL: "honeypot-mysql",
    HoneypotType.REDIS: "honeypot-redis",
    HoneypotType.ELASTICSEARCH: "honeypot-elasticsearch",
}

# Default ports for honeypots (container internal ports)
HONEYPOT_INTERNAL_PORTS = {
    HoneypotType.TELNET: 2323,
    HoneypotType.SSH: 2222,
    HoneypotType.HTTP_CAMERA: 8080,
    HoneypotType.MQTT: 1883,
    HoneypotType.FTP: 2121,
    HoneypotType.HTTP_ROUTER: 8081,
    HoneypotType.MYSQL: 3306,
    HoneypotType.REDIS: 6380,
    HoneypotType.ELASTICSEARCH: 9200,
}


class DockerManager:
    """Manages Docker containers for honeypots."""

    def __init__(self):
        """Initialize Docker client."""
        import os
        docker_host = os.environ.get('DOCKER_HOST', '')

        try:
            if docker_host:
                # Use explicit DOCKER_HOST (e.g., tcp://host.docker.internal:2375)
                logger.info(f"Connecting to Docker via {docker_host}")
                self.client = docker.DockerClient(base_url=docker_host)
            else:
                # Try unix socket first (Linux/Mac)
                try:
                    self.client = docker.DockerClient(base_url='unix://var/run/docker.sock')
                except:
                    # Fallback to from_env() for local development
                    self.client = docker.from_env()

            self.client.ping()
            logger.info("Docker client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Docker client: {e}")
            logger.warning("Docker features will be disabled. Honeypots cannot be started.")
            self.client = None
    
    def _get_image_name(self, honeypot_type: HoneypotType) -> str:
        """Get the Docker image name for a honeypot type."""
        return HONEYPOT_IMAGES.get(honeypot_type, "honeypot-generic")
    
    async def start_honeypot(self, honeypot: Honeypot) -> Dict[str, Any]:
        """Start a honeypot container."""
        if not self.client:
            raise DockerException("Docker client not available")
        
        image_name = self._get_image_name(honeypot.type)
        container_name = f"honeypot-{honeypot.id}"
        internal_port = HONEYPOT_INTERNAL_PORTS.get(honeypot.type, 8080)
        
        # Check if image exists, if not, log warning
        try:
            self.client.images.get(image_name)
        except NotFound:
            logger.warning(f"Image {image_name} not found. Please build it first.")
            # For development, we'll create a simple container
            # In production, you'd want to fail here
            raise DockerException(f"Image {image_name} not found. Please build honeypot images first.")
        
        # Determine API URL for honeypots to report back
        # Use host.docker.internal on Windows/Mac when backend runs locally
        api_url = os.environ.get('HONEYPOT_API_URL', 'http://host.docker.internal:8000')

        # Container configuration
        container_config = {
            "image": image_name,
            "name": container_name,
            "detach": True,
            "ports": {
                f"{internal_port}/tcp": honeypot.port
            },
            "environment": {
                "HONEYPOT_ID": str(honeypot.id),
                "HONEYPOT_NAME": honeypot.name,
                "HONEYPOT_TYPE": honeypot.type.value,
                "HONEYPOT_PORT": str(internal_port),
                "HONEYPOT_EXTERNAL_PORT": str(honeypot.port),  # External port for API logging
                "API_URL": api_url,
                "LOG_LEVEL": settings.log_level,
            },
            "network": settings.honeypot_network,
            "restart_policy": {"Name": "unless-stopped"},
            "labels": {
                "honeypot.id": str(honeypot.id),
                "honeypot.type": honeypot.type.value,
                "honeypot.name": honeypot.name,
            },
            "extra_hosts": {
                "host.docker.internal": "host-gateway"
            }
        }
        
        # Add custom config
        if honeypot.config:
            for key, value in honeypot.config.items():
                container_config["environment"][f"HONEYPOT_{key.upper()}"] = str(value)
        
        try:
            # Remove existing container if exists
            try:
                old_container = self.client.containers.get(container_name)
                old_container.remove(force=True)
                logger.info(f"Removed existing container: {container_name}")
            except NotFound:
                pass
            
            # Create and start container
            container = self.client.containers.run(**container_config)
            
            # Wait for container to be running
            await asyncio.sleep(1)
            container.reload()
            
            # Get container IP
            ip_address = None
            networks = container.attrs.get("NetworkSettings", {}).get("Networks", {})
            for network_name, network_info in networks.items():
                ip_address = network_info.get("IPAddress")
                if ip_address:
                    break
            
            logger.info(f"Started container {container_name} (ID: {container.short_id})")
            
            return {
                "container_id": container.id,
                "short_id": container.short_id,
                "ip_address": ip_address,
                "status": container.status
            }
            
        except APIError as e:
            logger.error(f"Docker API error: {e}")
            raise DockerException(f"Failed to start container: {e}")
    
    async def stop_honeypot(self, container_id: str) -> bool:
        """Stop and remove a honeypot container."""
        if not self.client:
            raise DockerException("Docker client not available")
        
        try:
            container = self.client.containers.get(container_id)
            container.stop(timeout=10)
            container.remove()
            logger.info(f"Stopped and removed container: {container_id[:12]}")
            return True
        except NotFound:
            logger.warning(f"Container not found: {container_id[:12]}")
            return True  # Already stopped/removed
        except APIError as e:
            logger.error(f"Failed to stop container: {e}")
            raise DockerException(f"Failed to stop container: {e}")
    
    async def get_container_status(self, container_id: str) -> Optional[str]:
        """Get the status of a container."""
        if not self.client:
            return None
        
        try:
            container = self.client.containers.get(container_id)
            return container.status
        except NotFound:
            return None
        except APIError as e:
            logger.error(f"Failed to get container status: {e}")
            return None
    
    async def get_container_logs(self, container_id: str, lines: int = 100) -> str:
        """Get logs from a container."""
        if not self.client:
            raise DockerException("Docker client not available")
        
        try:
            container = self.client.containers.get(container_id)
            logs = container.logs(tail=lines, timestamps=True)
            return logs.decode("utf-8", errors="replace")
        except NotFound:
            raise DockerException("Container not found")
        except APIError as e:
            logger.error(f"Failed to get container logs: {e}")
            raise DockerException(f"Failed to get logs: {e}")
    
    async def list_honeypot_containers(self) -> list:
        """List all honeypot containers."""
        if not self.client:
            return []
        
        try:
            containers = self.client.containers.list(
                all=True,
                filters={"label": "honeypot.id"}
            )
            
            return [
                {
                    "id": c.id,
                    "short_id": c.short_id,
                    "name": c.name,
                    "status": c.status,
                    "honeypot_id": c.labels.get("honeypot.id"),
                    "honeypot_type": c.labels.get("honeypot.type"),
                }
                for c in containers
            ]
        except APIError as e:
            logger.error(f"Failed to list containers: {e}")
            return []
    
    async def cleanup_orphaned_containers(self) -> int:
        """Remove containers that are no longer in the database."""
        if not self.client:
            return 0
        
        removed = 0
        containers = await self.list_honeypot_containers()
        
        for container_info in containers:
            if container_info["status"] in ["exited", "dead"]:
                try:
                    container = self.client.containers.get(container_info["id"])
                    container.remove()
                    removed += 1
                    logger.info(f"Cleaned up orphaned container: {container_info['name']}")
                except Exception as e:
                    logger.error(f"Failed to cleanup container: {e}")
        
        return removed
    
    async def build_honeypot_image(self, honeypot_type: HoneypotType, path: str) -> bool:
        """Build a honeypot Docker image."""
        if not self.client:
            raise DockerException("Docker client not available")
        
        image_name = self._get_image_name(honeypot_type)
        
        try:
            logger.info(f"Building image {image_name} from {path}")
            image, logs = self.client.images.build(
                path=path,
                tag=image_name,
                rm=True
            )
            
            for log in logs:
                if "stream" in log:
                    logger.debug(log["stream"].strip())
            
            logger.info(f"Successfully built image: {image_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to build image: {e}")
            raise DockerException(f"Failed to build image: {e}")
    
    def check_docker_available(self) -> bool:
        """Check if Docker is available and running."""
        if not self.client:
            return False
        
        try:
            self.client.ping()
            return True
        except Exception:
            return False

