"""Honeypot management API routes."""
import logging
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from ..database import get_db
from ..models import Honeypot, HoneypotStatus, HoneypotType, AttackEvent
from ..schemas import (
    HoneypotCreate,
    HoneypotUpdate,
    HoneypotResponse,
    HoneypotListResponse,
    MessageResponse
)
from ..services.docker_manager import DockerManager

logger = logging.getLogger(__name__)
router = APIRouter()

# Default internal ports for honeypot types
DEFAULT_INTERNAL_PORTS = {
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


@router.get("", response_model=HoneypotListResponse)
async def list_honeypots(
    status_filter: Optional[HoneypotStatus] = Query(None, alias="status"),
    type_filter: Optional[HoneypotType] = Query(None, alias="type"),
    db: AsyncSession = Depends(get_db)
):
    """List all honeypots with optional filtering."""
    query = select(Honeypot)
    
    if status_filter:
        query = query.where(Honeypot.status == status_filter)
    if type_filter:
        query = query.where(Honeypot.type == type_filter)
    
    query = query.order_by(Honeypot.created_at.desc())
    result = await db.execute(query)
    honeypots = result.scalars().all()
    
    # Get attack counts for each honeypot
    honeypot_responses = []
    for hp in honeypots:
        count_query = select(func.count(AttackEvent.id)).where(
            AttackEvent.honeypot_id == hp.id
        )
        count_result = await db.execute(count_query)
        attack_count = count_result.scalar() or 0
        
        hp_dict = {
            "id": hp.id,
            "name": hp.name,
            "type": hp.type,
            "port": hp.port,
            "internal_port": hp.internal_port,
            "container_id": hp.container_id,
            "status": hp.status,
            "ip_address": hp.ip_address,
            "config": hp.config,
            "created_at": hp.created_at,
            "updated_at": hp.updated_at,
            "attack_count": attack_count
        }
        honeypot_responses.append(HoneypotResponse(**hp_dict))
    
    return HoneypotListResponse(
        honeypots=honeypot_responses,
        total=len(honeypot_responses)
    )


@router.get("/{honeypot_id}", response_model=HoneypotResponse)
async def get_honeypot(
    honeypot_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific honeypot by ID."""
    query = select(Honeypot).where(Honeypot.id == honeypot_id)
    result = await db.execute(query)
    honeypot = result.scalar_one_or_none()
    
    if not honeypot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Honeypot with ID {honeypot_id} not found"
        )
    
    # Get attack count
    count_query = select(func.count(AttackEvent.id)).where(
        AttackEvent.honeypot_id == honeypot.id
    )
    count_result = await db.execute(count_query)
    attack_count = count_result.scalar() or 0
    
    return HoneypotResponse(
        id=honeypot.id,
        name=honeypot.name,
        type=honeypot.type,
        port=honeypot.port,
        internal_port=honeypot.internal_port,
        container_id=honeypot.container_id,
        status=honeypot.status,
        ip_address=honeypot.ip_address,
        config=honeypot.config,
        created_at=honeypot.created_at,
        updated_at=honeypot.updated_at,
        attack_count=attack_count
    )


@router.post("", response_model=HoneypotResponse, status_code=status.HTTP_201_CREATED)
async def create_honeypot(
    honeypot_data: HoneypotCreate,
    auto_start: bool = Query(True, description="Automatically start the honeypot after creation"),
    db: AsyncSession = Depends(get_db)
):
    """Create and optionally deploy a new honeypot."""
    # Check if port is already in use
    existing_query = select(Honeypot).where(Honeypot.port == honeypot_data.port)
    existing_result = await db.execute(existing_query)
    if existing_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Port {honeypot_data.port} is already in use by another honeypot"
        )
    
    # Create honeypot record
    internal_port = DEFAULT_INTERNAL_PORTS.get(honeypot_data.type, 8080)
    
    honeypot = Honeypot(
        name=honeypot_data.name,
        type=honeypot_data.type,
        port=honeypot_data.port,
        internal_port=internal_port,
        config=honeypot_data.config or {},
        status=HoneypotStatus.STOPPED
    )
    
    db.add(honeypot)
    await db.commit()
    await db.refresh(honeypot)
    
    logger.info(f"Created honeypot: {honeypot.name} (type={honeypot.type}, port={honeypot.port})")
    
    # Auto-start if requested
    if auto_start:
        try:
            docker_manager = DockerManager()
            container_info = await docker_manager.start_honeypot(honeypot)
            
            honeypot.container_id = container_info.get("container_id")
            honeypot.ip_address = container_info.get("ip_address")
            honeypot.status = HoneypotStatus.RUNNING
            
            await db.commit()
            await db.refresh(honeypot)
            
            logger.info(f"Started honeypot container: {honeypot.container_id}")
        except Exception as e:
            logger.error(f"Failed to start honeypot: {e}")
            honeypot.status = HoneypotStatus.ERROR
            await db.commit()
            await db.refresh(honeypot)
    
    return HoneypotResponse(
        id=honeypot.id,
        name=honeypot.name,
        type=honeypot.type,
        port=honeypot.port,
        internal_port=honeypot.internal_port,
        container_id=honeypot.container_id,
        status=honeypot.status,
        ip_address=honeypot.ip_address,
        config=honeypot.config,
        created_at=honeypot.created_at,
        updated_at=honeypot.updated_at,
        attack_count=0
    )


@router.patch("/{honeypot_id}", response_model=HoneypotResponse)
async def update_honeypot(
    honeypot_id: UUID,
    honeypot_data: HoneypotUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update honeypot configuration."""
    query = select(Honeypot).where(Honeypot.id == honeypot_id)
    result = await db.execute(query)
    honeypot = result.scalar_one_or_none()
    
    if not honeypot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Honeypot with ID {honeypot_id} not found"
        )
    
    # Update fields
    if honeypot_data.name is not None:
        honeypot.name = honeypot_data.name
    if honeypot_data.config is not None:
        honeypot.config = honeypot_data.config
    
    await db.commit()
    await db.refresh(honeypot)
    
    # Get attack count
    count_query = select(func.count(AttackEvent.id)).where(
        AttackEvent.honeypot_id == honeypot.id
    )
    count_result = await db.execute(count_query)
    attack_count = count_result.scalar() or 0
    
    return HoneypotResponse(
        id=honeypot.id,
        name=honeypot.name,
        type=honeypot.type,
        port=honeypot.port,
        internal_port=honeypot.internal_port,
        container_id=honeypot.container_id,
        status=honeypot.status,
        ip_address=honeypot.ip_address,
        config=honeypot.config,
        created_at=honeypot.created_at,
        updated_at=honeypot.updated_at,
        attack_count=attack_count
    )


@router.delete("/{honeypot_id}", response_model=MessageResponse)
async def delete_honeypot(
    honeypot_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Delete a honeypot and stop its container."""
    query = select(Honeypot).where(Honeypot.id == honeypot_id)
    result = await db.execute(query)
    honeypot = result.scalar_one_or_none()
    
    if not honeypot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Honeypot with ID {honeypot_id} not found"
        )
    
    # Stop container if running
    if honeypot.container_id and honeypot.status == HoneypotStatus.RUNNING:
        try:
            docker_manager = DockerManager()
            await docker_manager.stop_honeypot(honeypot.container_id)
            logger.info(f"Stopped honeypot container: {honeypot.container_id}")
        except Exception as e:
            logger.error(f"Failed to stop container: {e}")
    
    # Delete honeypot record
    await db.delete(honeypot)
    await db.commit()
    
    logger.info(f"Deleted honeypot: {honeypot.name}")
    
    return MessageResponse(message=f"Honeypot '{honeypot.name}' deleted successfully")


@router.post("/{honeypot_id}/start", response_model=HoneypotResponse)
async def start_honeypot(
    honeypot_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Start a honeypot container."""
    query = select(Honeypot).where(Honeypot.id == honeypot_id)
    result = await db.execute(query)
    honeypot = result.scalar_one_or_none()
    
    if not honeypot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Honeypot with ID {honeypot_id} not found"
        )
    
    if honeypot.status == HoneypotStatus.RUNNING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Honeypot is already running"
        )
    
    try:
        honeypot.status = HoneypotStatus.STARTING
        await db.commit()
        
        docker_manager = DockerManager()
        container_info = await docker_manager.start_honeypot(honeypot)
        
        honeypot.container_id = container_info.get("container_id")
        honeypot.ip_address = container_info.get("ip_address")
        honeypot.status = HoneypotStatus.RUNNING
        
        await db.commit()
        await db.refresh(honeypot)
        
        logger.info(f"Started honeypot: {honeypot.name}")
        
    except Exception as e:
        honeypot.status = HoneypotStatus.ERROR
        await db.commit()
        logger.error(f"Failed to start honeypot: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start honeypot: {str(e)}"
        )
    
    return HoneypotResponse(
        id=honeypot.id,
        name=honeypot.name,
        type=honeypot.type,
        port=honeypot.port,
        internal_port=honeypot.internal_port,
        container_id=honeypot.container_id,
        status=honeypot.status,
        ip_address=honeypot.ip_address,
        config=honeypot.config,
        created_at=honeypot.created_at,
        updated_at=honeypot.updated_at,
        attack_count=0
    )


@router.post("/{honeypot_id}/stop", response_model=HoneypotResponse)
async def stop_honeypot(
    honeypot_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Stop a honeypot container."""
    query = select(Honeypot).where(Honeypot.id == honeypot_id)
    result = await db.execute(query)
    honeypot = result.scalar_one_or_none()
    
    if not honeypot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Honeypot with ID {honeypot_id} not found"
        )
    
    if honeypot.status != HoneypotStatus.RUNNING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Honeypot is not running"
        )
    
    try:
        honeypot.status = HoneypotStatus.STOPPING
        await db.commit()
        
        if honeypot.container_id:
            docker_manager = DockerManager()
            await docker_manager.stop_honeypot(honeypot.container_id)
        
        honeypot.status = HoneypotStatus.STOPPED
        honeypot.container_id = None
        honeypot.ip_address = None
        
        await db.commit()
        await db.refresh(honeypot)
        
        logger.info(f"Stopped honeypot: {honeypot.name}")
        
    except Exception as e:
        honeypot.status = HoneypotStatus.ERROR
        await db.commit()
        logger.error(f"Failed to stop honeypot: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to stop honeypot: {str(e)}"
        )
    
    return HoneypotResponse(
        id=honeypot.id,
        name=honeypot.name,
        type=honeypot.type,
        port=honeypot.port,
        internal_port=honeypot.internal_port,
        container_id=honeypot.container_id,
        status=honeypot.status,
        ip_address=honeypot.ip_address,
        config=honeypot.config,
        created_at=honeypot.created_at,
        updated_at=honeypot.updated_at,
        attack_count=0
    )


@router.get("/{honeypot_id}/logs")
async def get_honeypot_logs(
    honeypot_id: UUID,
    lines: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
):
    """Get logs from a honeypot container."""
    query = select(Honeypot).where(Honeypot.id == honeypot_id)
    result = await db.execute(query)
    honeypot = result.scalar_one_or_none()
    
    if not honeypot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Honeypot with ID {honeypot_id} not found"
        )
    
    if not honeypot.container_id:
        return {"logs": "", "message": "No container running"}
    
    try:
        docker_manager = DockerManager()
        logs = await docker_manager.get_container_logs(honeypot.container_id, lines)
        return {"logs": logs}
    except Exception as e:
        logger.error(f"Failed to get logs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get container logs: {str(e)}"
        )

