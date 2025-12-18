"""SQLAlchemy database models."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, ForeignKey, Float, Boolean, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, INET
import uuid
import enum
from .database import Base


class HoneypotType(str, enum.Enum):
    """Types of honeypots available."""
    TELNET = "telnet"
    SSH = "ssh"
    HTTP_CAMERA = "http_camera"
    MQTT = "mqtt"
    FTP = "ftp"
    HTTP_ROUTER = "http_router"
    MYSQL = "mysql"
    REDIS = "redis"
    ELASTICSEARCH = "elasticsearch"


class HoneypotStatus(str, enum.Enum):
    """Honeypot container status."""
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    ERROR = "error"


class Honeypot(Base):
    """Honeypot configuration and status."""
    __tablename__ = "honeypots"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    type = Column(SQLEnum(HoneypotType), nullable=False)
    port = Column(Integer, nullable=False)
    internal_port = Column(Integer, nullable=False)
    container_id = Column(String(100), nullable=True)
    status = Column(SQLEnum(HoneypotStatus), default=HoneypotStatus.STOPPED)
    ip_address = Column(String(45), nullable=True)
    config = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    attacks = relationship("AttackEvent", back_populates="honeypot", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Honeypot(name='{self.name}', type='{self.type}', status='{self.status}')>"


class AttackEvent(Base):
    """Individual attack event logged by honeypots."""
    __tablename__ = "attack_events"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    honeypot_id = Column(UUID(as_uuid=True), ForeignKey("honeypots.id"), nullable=False)
    source_ip = Column(String(45), nullable=False)  # Using String for IP to support both IPv4 and IPv6
    source_port = Column(Integer, nullable=True)
    attack_type = Column(String(50), nullable=False)
    protocol = Column(String(20), nullable=True)
    payload = Column(Text, nullable=True)
    credentials = Column(JSON, nullable=True)  # {username, password}
    command = Column(Text, nullable=True)  # Commands executed by attacker
    geo_location = Column(JSON, nullable=True)  # {country, city, lat, lng}
    raw_data = Column(Text, nullable=True)  # Raw packet/request data
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    honeypot = relationship("Honeypot", back_populates="attacks")
    
    def __repr__(self):
        return f"<AttackEvent(source_ip='{self.source_ip}', type='{self.attack_type}')>"


class AttackerProfile(Base):
    """Aggregated attacker behavior profile."""
    __tablename__ = "attacker_profiles"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    ip_address = Column(String(45), unique=True, nullable=False, index=True)
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow)
    total_attacks = Column(Integer, default=0)
    unique_honeypots_targeted = Column(Integer, default=0)
    attack_types = Column(JSON, default=list)  # List of attack types used
    credentials_tried = Column(JSON, default=list)  # List of credential pairs
    geo_location = Column(JSON, nullable=True)
    threat_score = Column(Float, default=0.0)  # 0-100 threat score
    is_known_malicious = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)
    
    def __repr__(self):
        return f"<AttackerProfile(ip='{self.ip_address}', attacks={self.total_attacks})>"


class SystemLog(Base):
    """System event logs for auditing."""
    __tablename__ = "system_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    level = Column(String(20), nullable=False)  # INFO, WARNING, ERROR
    source = Column(String(100), nullable=False)  # Component that generated log
    message = Column(Text, nullable=False)
    details = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    def __repr__(self):
        return f"<SystemLog(level='{self.level}', source='{self.source}')>"

