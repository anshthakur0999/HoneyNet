"""Pydantic schemas for request/response validation."""
from datetime import datetime
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, Field
from uuid import UUID
from .models import HoneypotType, HoneypotStatus


# ==================== Honeypot Schemas ====================

class HoneypotBase(BaseModel):
    """Base honeypot schema."""
    name: str = Field(..., min_length=1, max_length=100)
    type: HoneypotType
    port: int = Field(..., ge=1, le=65535)
    config: Optional[Dict[str, Any]] = Field(default_factory=dict)


class HoneypotCreate(HoneypotBase):
    """Schema for creating a new honeypot."""
    pass


class HoneypotUpdate(BaseModel):
    """Schema for updating a honeypot."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    config: Optional[Dict[str, Any]] = None


class HoneypotResponse(HoneypotBase):
    """Schema for honeypot response."""
    id: UUID
    internal_port: int
    container_id: Optional[str]
    status: HoneypotStatus
    ip_address: Optional[str]
    created_at: datetime
    updated_at: datetime
    attack_count: Optional[int] = 0
    
    class Config:
        from_attributes = True


class HoneypotListResponse(BaseModel):
    """Schema for list of honeypots."""
    honeypots: List[HoneypotResponse]
    total: int


# ==================== Attack Event Schemas ====================

class AttackEventBase(BaseModel):
    """Base attack event schema."""
    source_ip: str
    source_port: Optional[int] = None
    attack_type: str
    protocol: Optional[str] = None
    payload: Optional[str] = None
    credentials: Optional[Dict[str, str]] = None
    command: Optional[str] = None
    raw_data: Optional[str] = None


class AttackEventCreate(AttackEventBase):
    """Schema for logging a new attack event."""
    honeypot_id: UUID


class AttackEventInternal(AttackEventBase):
    """Schema for internal attack event creation (from honeypots)."""
    honeypot_port: int  # Used to identify honeypot


class AttackEventResponse(AttackEventBase):
    """Schema for attack event response."""
    id: int
    honeypot_id: UUID
    honeypot_name: Optional[str] = None
    honeypot_type: Optional[HoneypotType] = None
    geo_location: Optional[Dict[str, Any]] = None
    timestamp: datetime
    
    class Config:
        from_attributes = True


class AttackEventListResponse(BaseModel):
    """Schema for list of attack events."""
    attacks: List[AttackEventResponse]
    total: int
    page: int
    page_size: int


# ==================== Attacker Profile Schemas ====================

class AttackerProfileResponse(BaseModel):
    """Schema for attacker profile response."""
    id: int
    ip_address: str
    first_seen: datetime
    last_seen: datetime
    total_attacks: int
    unique_honeypots_targeted: int
    attack_types: List[str]
    geo_location: Optional[Dict[str, Any]]
    threat_score: float
    is_known_malicious: bool
    
    class Config:
        from_attributes = True


# ==================== Analytics Schemas ====================

class DashboardStats(BaseModel):
    """Dashboard summary statistics."""
    active_honeypots: int
    total_attacks_today: int
    total_attacks_week: int
    total_attacks_all: int
    unique_attackers_today: int
    unique_attackers_all: int
    top_attack_types: List[Dict[str, Any]]
    top_targeted_honeypots: List[Dict[str, Any]]
    attacks_by_hour: List[Dict[str, Any]]


class AttackTrend(BaseModel):
    """Attack trend data point."""
    timestamp: datetime
    count: int


class GeoAttackData(BaseModel):
    """Geographic attack data."""
    country: str
    country_code: str
    count: int
    lat: Optional[float]
    lng: Optional[float]


# ==================== WebSocket Schemas ====================

class WSAttackEvent(BaseModel):
    """WebSocket attack event message."""
    type: str = "attack"
    data: AttackEventResponse


class WSHoneypotStatus(BaseModel):
    """WebSocket honeypot status update."""
    type: str = "honeypot_status"
    honeypot_id: UUID
    status: HoneypotStatus


# ==================== Generic Schemas ====================

class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    success: bool = True


class ErrorResponse(BaseModel):
    """Error response schema."""
    detail: str
    error_code: Optional[str] = None

