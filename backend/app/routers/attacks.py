"""Attack events API routes."""
import logging
from datetime import datetime, timedelta
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_

from ..database import get_db
from ..models import AttackEvent, Honeypot, AttackerProfile
from ..schemas import (
    AttackEventCreate,
    AttackEventInternal,
    AttackEventResponse,
    AttackEventListResponse,
    AttackerProfileResponse,
    MessageResponse
)
from ..services.attack_logger import AttackLogger

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=AttackEventListResponse)
async def list_attacks(
    honeypot_id: Optional[UUID] = Query(None, description="Filter by honeypot ID"),
    source_ip: Optional[str] = Query(None, description="Filter by source IP"),
    attack_type: Optional[str] = Query(None, description="Filter by attack type"),
    start_date: Optional[datetime] = Query(None, description="Start date for time range"),
    end_date: Optional[datetime] = Query(None, description="End date for time range"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=500, description="Items per page"),
    db: AsyncSession = Depends(get_db)
):
    """List attack events with filtering and pagination."""
    # Build query
    query = select(AttackEvent).join(Honeypot)
    count_query = select(func.count(AttackEvent.id))
    
    # Apply filters
    filters = []
    if honeypot_id:
        filters.append(AttackEvent.honeypot_id == honeypot_id)
    if source_ip:
        # Support partial IP matching (e.g., "192.168" matches "192.168.1.1")
        filters.append(AttackEvent.source_ip.ilike(f"%{source_ip}%"))
    if attack_type:
        filters.append(AttackEvent.attack_type.ilike(f"%{attack_type}%"))
    if start_date:
        filters.append(AttackEvent.timestamp >= start_date)
    if end_date:
        filters.append(AttackEvent.timestamp <= end_date)
    
    if filters:
        query = query.where(and_(*filters))
        count_query = count_query.where(and_(*filters))
    
    # Get total count
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0
    
    # Apply pagination and ordering
    offset = (page - 1) * page_size
    query = query.order_by(AttackEvent.timestamp.desc()).offset(offset).limit(page_size)
    
    result = await db.execute(query)
    attacks = result.scalars().all()
    
    # Build response with honeypot details
    attack_responses = []
    for attack in attacks:
        # Get honeypot details
        hp_query = select(Honeypot).where(Honeypot.id == attack.honeypot_id)
        hp_result = await db.execute(hp_query)
        honeypot = hp_result.scalar_one_or_none()
        
        attack_responses.append(AttackEventResponse(
            id=attack.id,
            honeypot_id=attack.honeypot_id,
            honeypot_name=honeypot.name if honeypot else None,
            honeypot_type=honeypot.type if honeypot else None,
            source_ip=attack.source_ip,
            source_port=attack.source_port,
            attack_type=attack.attack_type,
            protocol=attack.protocol,
            payload=attack.payload,
            credentials=attack.credentials,
            command=attack.command,
            geo_location=attack.geo_location,
            raw_data=attack.raw_data,
            timestamp=attack.timestamp
        ))
    
    return AttackEventListResponse(
        attacks=attack_responses,
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("/recent", response_model=List[AttackEventResponse])
async def get_recent_attacks(
    limit: int = Query(20, ge=1, le=100, description="Number of recent attacks"),
    db: AsyncSession = Depends(get_db)
):
    """Get most recent attack events."""
    query = (
        select(AttackEvent)
        .join(Honeypot)
        .order_by(AttackEvent.timestamp.desc())
        .limit(limit)
    )
    
    result = await db.execute(query)
    attacks = result.scalars().all()
    
    attack_responses = []
    for attack in attacks:
        hp_query = select(Honeypot).where(Honeypot.id == attack.honeypot_id)
        hp_result = await db.execute(hp_query)
        honeypot = hp_result.scalar_one_or_none()
        
        attack_responses.append(AttackEventResponse(
            id=attack.id,
            honeypot_id=attack.honeypot_id,
            honeypot_name=honeypot.name if honeypot else None,
            honeypot_type=honeypot.type if honeypot else None,
            source_ip=attack.source_ip,
            source_port=attack.source_port,
            attack_type=attack.attack_type,
            protocol=attack.protocol,
            payload=attack.payload,
            credentials=attack.credentials,
            command=attack.command,
            geo_location=attack.geo_location,
            raw_data=attack.raw_data,
            timestamp=attack.timestamp
        ))
    
    return attack_responses


@router.get("/{attack_id}", response_model=AttackEventResponse)
async def get_attack(
    attack_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific attack event by ID."""
    query = select(AttackEvent).where(AttackEvent.id == attack_id)
    result = await db.execute(query)
    attack = result.scalar_one_or_none()
    
    if not attack:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Attack event with ID {attack_id} not found"
        )
    
    # Get honeypot details
    hp_query = select(Honeypot).where(Honeypot.id == attack.honeypot_id)
    hp_result = await db.execute(hp_query)
    honeypot = hp_result.scalar_one_or_none()
    
    return AttackEventResponse(
        id=attack.id,
        honeypot_id=attack.honeypot_id,
        honeypot_name=honeypot.name if honeypot else None,
        honeypot_type=honeypot.type if honeypot else None,
        source_ip=attack.source_ip,
        source_port=attack.source_port,
        attack_type=attack.attack_type,
        protocol=attack.protocol,
        payload=attack.payload,
        credentials=attack.credentials,
        command=attack.command,
        geo_location=attack.geo_location,
        raw_data=attack.raw_data,
        timestamp=attack.timestamp
    )


@router.post("/log", response_model=AttackEventResponse, status_code=status.HTTP_201_CREATED)
async def log_attack(
    attack_data: AttackEventInternal,
    db: AsyncSession = Depends(get_db)
):
    """Log an attack event from a honeypot (internal API)."""
    # Find honeypot by port
    query = select(Honeypot).where(Honeypot.port == attack_data.honeypot_port)
    result = await db.execute(query)
    honeypot = result.scalar_one_or_none()
    
    if not honeypot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No honeypot found on port {attack_data.honeypot_port}"
        )
    
    # Log the attack
    attack_logger = AttackLogger(db)
    attack = await attack_logger.log_attack(
        honeypot_id=honeypot.id,
        source_ip=attack_data.source_ip,
        source_port=attack_data.source_port,
        attack_type=attack_data.attack_type,
        protocol=attack_data.protocol,
        payload=attack_data.payload,
        credentials=attack_data.credentials,
        command=attack_data.command,
        raw_data=attack_data.raw_data
    )
    
    return AttackEventResponse(
        id=attack.id,
        honeypot_id=attack.honeypot_id,
        honeypot_name=honeypot.name,
        honeypot_type=honeypot.type,
        source_ip=attack.source_ip,
        source_port=attack.source_port,
        attack_type=attack.attack_type,
        protocol=attack.protocol,
        payload=attack.payload,
        credentials=attack.credentials,
        command=attack.command,
        geo_location=attack.geo_location,
        raw_data=attack.raw_data,
        timestamp=attack.timestamp
    )


@router.get("/types/list")
async def get_attack_types(
    db: AsyncSession = Depends(get_db)
):
    """Get list of unique attack types."""
    query = select(AttackEvent.attack_type).distinct()
    result = await db.execute(query)
    types = [row[0] for row in result.fetchall()]
    
    return {"attack_types": types}


@router.get("/attackers/profiles", response_model=List[AttackerProfileResponse])
async def list_attacker_profiles(
    min_attacks: int = Query(1, ge=1, description="Minimum number of attacks"),
    limit: int = Query(50, ge=1, le=200, description="Maximum profiles to return"),
    db: AsyncSession = Depends(get_db)
):
    """Get attacker profiles sorted by threat score."""
    query = (
        select(AttackerProfile)
        .where(AttackerProfile.total_attacks >= min_attacks)
        .order_by(AttackerProfile.threat_score.desc())
        .limit(limit)
    )
    
    result = await db.execute(query)
    profiles = result.scalars().all()
    
    return [
        AttackerProfileResponse(
            id=p.id,
            ip_address=p.ip_address,
            first_seen=p.first_seen,
            last_seen=p.last_seen,
            total_attacks=p.total_attacks,
            unique_honeypots_targeted=p.unique_honeypots_targeted,
            attack_types=p.attack_types or [],
            geo_location=p.geo_location,
            threat_score=p.threat_score,
            is_known_malicious=p.is_known_malicious
        )
        for p in profiles
    ]


@router.get("/attackers/{ip_address}", response_model=AttackerProfileResponse)
async def get_attacker_profile(
    ip_address: str,
    db: AsyncSession = Depends(get_db)
):
    """Get profile for a specific attacker IP."""
    query = select(AttackerProfile).where(AttackerProfile.ip_address == ip_address)
    result = await db.execute(query)
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No profile found for IP {ip_address}"
        )
    
    return AttackerProfileResponse(
        id=profile.id,
        ip_address=profile.ip_address,
        first_seen=profile.first_seen,
        last_seen=profile.last_seen,
        total_attacks=profile.total_attacks,
        unique_honeypots_targeted=profile.unique_honeypots_targeted,
        attack_types=profile.attack_types or [],
        geo_location=profile.geo_location,
        threat_score=profile.threat_score,
        is_known_malicious=profile.is_known_malicious
    )


@router.delete("", response_model=MessageResponse)
async def clear_attacks(
    before_date: Optional[datetime] = Query(None, description="Delete attacks before this date"),
    honeypot_id: Optional[UUID] = Query(None, description="Delete attacks for specific honeypot"),
    db: AsyncSession = Depends(get_db)
):
    """Clear attack events (admin function)."""
    from sqlalchemy import delete
    
    stmt = delete(AttackEvent)
    filters = []
    
    if before_date:
        filters.append(AttackEvent.timestamp < before_date)
    if honeypot_id:
        filters.append(AttackEvent.honeypot_id == honeypot_id)
    
    if filters:
        stmt = stmt.where(and_(*filters))
    
    result = await db.execute(stmt)
    await db.commit()
    
    deleted_count = result.rowcount
    logger.info(f"Deleted {deleted_count} attack events")
    
    return MessageResponse(
        message=f"Deleted {deleted_count} attack events",
        success=True
    )

