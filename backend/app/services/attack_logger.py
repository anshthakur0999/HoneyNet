"""Attack event logging service."""
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from ..models import AttackEvent, AttackerProfile, Honeypot
from ..config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class AttackLogger:
    """Service for logging and processing attack events."""
    
    def __init__(self, db: AsyncSession):
        """Initialize attack logger."""
        self.db = db
    
    async def log_attack(
        self,
        honeypot_id: UUID,
        source_ip: str,
        attack_type: str,
        source_port: Optional[int] = None,
        protocol: Optional[str] = None,
        payload: Optional[str] = None,
        credentials: Optional[Dict[str, str]] = None,
        command: Optional[str] = None,
        raw_data: Optional[str] = None
    ) -> AttackEvent:
        """Log a new attack event."""
        
        # Get geolocation (simplified - in production use a real GeoIP service)
        geo_location = await self._get_geo_location(source_ip)
        
        # Create attack event
        attack = AttackEvent(
            honeypot_id=honeypot_id,
            source_ip=source_ip,
            source_port=source_port,
            attack_type=attack_type,
            protocol=protocol,
            payload=payload,
            credentials=credentials,
            command=command,
            raw_data=raw_data,
            geo_location=geo_location,
            timestamp=datetime.utcnow()
        )
        
        self.db.add(attack)
        await self.db.commit()
        await self.db.refresh(attack)
        
        logger.info(
            f"Logged attack: {attack_type} from {source_ip} to honeypot {honeypot_id}"
        )
        
        # Update attacker profile
        await self._update_attacker_profile(
            source_ip=source_ip,
            honeypot_id=honeypot_id,
            attack_type=attack_type,
            credentials=credentials,
            geo_location=geo_location
        )
        
        return attack
    
    async def _get_geo_location(self, ip_address: str) -> Optional[Dict[str, Any]]:
        """Get geographic location for an IP address."""
        # Skip private/local IPs
        if self._is_private_ip(ip_address):
            return {
                "country": "Local",
                "country_code": "LO",
                "city": "Local Network",
                "lat": 0,
                "lng": 0
            }
        
        # In production, use a real GeoIP service like MaxMind or ip-api
        # For now, return a placeholder
        try:
            # You could integrate with ip-api.com or similar
            # import httpx
            # async with httpx.AsyncClient() as client:
            #     response = await client.get(f"http://ip-api.com/json/{ip_address}")
            #     data = response.json()
            #     return {
            #         "country": data.get("country"),
            #         "country_code": data.get("countryCode"),
            #         "city": data.get("city"),
            #         "lat": data.get("lat"),
            #         "lng": data.get("lon")
            #     }
            
            # Placeholder for development
            return {
                "country": "Unknown",
                "country_code": "XX",
                "city": "Unknown",
                "lat": None,
                "lng": None
            }
        except Exception as e:
            logger.error(f"Failed to get geolocation: {e}")
            return None
    
    def _is_private_ip(self, ip_address: str) -> bool:
        """Check if an IP address is private."""
        try:
            parts = ip_address.split(".")
            if len(parts) != 4:
                return False
            
            first = int(parts[0])
            second = int(parts[1])
            
            # 10.x.x.x
            if first == 10:
                return True
            # 172.16.x.x - 172.31.x.x
            if first == 172 and 16 <= second <= 31:
                return True
            # 192.168.x.x
            if first == 192 and second == 168:
                return True
            # 127.x.x.x
            if first == 127:
                return True
            
            return False
        except Exception:
            return False
    
    async def _update_attacker_profile(
        self,
        source_ip: str,
        honeypot_id: UUID,
        attack_type: str,
        credentials: Optional[Dict[str, str]] = None,
        geo_location: Optional[Dict[str, Any]] = None
    ):
        """Update or create attacker profile."""
        try:
            # Find existing profile
            query = select(AttackerProfile).where(
                AttackerProfile.ip_address == source_ip
            )
            result = await self.db.execute(query)
            profile = result.scalar_one_or_none()
            
            now = datetime.utcnow()
            
            if profile:
                # Update existing profile
                profile.last_seen = now
                profile.total_attacks += 1
                
                # Update attack types
                if attack_type not in (profile.attack_types or []):
                    profile.attack_types = (profile.attack_types or []) + [attack_type]
                
                # Update credentials tried
                if credentials:
                    cred_list = profile.credentials_tried or []
                    cred_entry = f"{credentials.get('username', '')}:{credentials.get('password', '')}"
                    if cred_entry not in cred_list:
                        profile.credentials_tried = cred_list + [cred_entry]
                
                # Update unique honeypots targeted
                honeypots_query = select(
                    func.count(func.distinct(AttackEvent.honeypot_id))
                ).where(AttackEvent.source_ip == source_ip)
                honeypots_result = await self.db.execute(honeypots_query)
                profile.unique_honeypots_targeted = honeypots_result.scalar() or 0
                
                # Recalculate threat score
                profile.threat_score = self._calculate_threat_score(profile)
                
            else:
                # Create new profile
                profile = AttackerProfile(
                    ip_address=source_ip,
                    first_seen=now,
                    last_seen=now,
                    total_attacks=1,
                    unique_honeypots_targeted=1,
                    attack_types=[attack_type],
                    credentials_tried=[
                        f"{credentials.get('username', '')}:{credentials.get('password', '')}"
                    ] if credentials else [],
                    geo_location=geo_location,
                    threat_score=10.0  # Initial score
                )
                self.db.add(profile)
            
            await self.db.commit()
            
        except Exception as e:
            logger.error(f"Failed to update attacker profile: {e}")
            # Don't fail the main attack logging
    
    def _calculate_threat_score(self, profile: AttackerProfile) -> float:
        """Calculate threat score for an attacker (0-100)."""
        score = 0.0
        
        # Base score from attack count
        if profile.total_attacks >= 100:
            score += 30
        elif profile.total_attacks >= 50:
            score += 25
        elif profile.total_attacks >= 20:
            score += 20
        elif profile.total_attacks >= 10:
            score += 15
        elif profile.total_attacks >= 5:
            score += 10
        else:
            score += 5
        
        # Score from targeting multiple honeypots
        if profile.unique_honeypots_targeted >= 5:
            score += 20
        elif profile.unique_honeypots_targeted >= 3:
            score += 15
        elif profile.unique_honeypots_targeted >= 2:
            score += 10
        else:
            score += 5
        
        # Score from variety of attack types
        num_attack_types = len(profile.attack_types or [])
        if num_attack_types >= 5:
            score += 20
        elif num_attack_types >= 3:
            score += 15
        elif num_attack_types >= 2:
            score += 10
        else:
            score += 5
        
        # Score from credential attempts
        num_creds = len(profile.credentials_tried or [])
        if num_creds >= 50:
            score += 20
        elif num_creds >= 20:
            score += 15
        elif num_creds >= 10:
            score += 10
        elif num_creds >= 5:
            score += 5
        
        # Persistence bonus (attacks over time)
        if profile.first_seen and profile.last_seen:
            duration = (profile.last_seen - profile.first_seen).days
            if duration >= 30:
                score += 10
            elif duration >= 7:
                score += 5
        
        # Cap at 100
        return min(score, 100.0)


async def broadcast_attack_event(attack: AttackEvent, honeypot: Honeypot):
    """Broadcast attack event via WebSocket."""
    from ..main import broadcast_attack
    
    attack_data = {
        "id": attack.id,
        "honeypot_id": str(attack.honeypot_id),
        "honeypot_name": honeypot.name,
        "honeypot_type": honeypot.type.value,
        "source_ip": attack.source_ip,
        "source_port": attack.source_port,
        "attack_type": attack.attack_type,
        "protocol": attack.protocol,
        "credentials": attack.credentials,
        "geo_location": attack.geo_location,
        "timestamp": attack.timestamp.isoformat()
    }
    
    await broadcast_attack(attack_data)

