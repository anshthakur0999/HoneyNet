"""Analytics API routes."""
import logging
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, text

from ..database import get_db
from ..models import AttackEvent, Honeypot, HoneypotStatus, AttackerProfile
from ..schemas import DashboardStats, GeoAttackData

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/summary", response_model=DashboardStats)
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db)
):
    """Get dashboard summary statistics."""
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=7)
    
    # Active honeypots count
    active_query = select(func.count(Honeypot.id)).where(
        Honeypot.status == HoneypotStatus.RUNNING
    )
    active_result = await db.execute(active_query)
    active_honeypots = active_result.scalar() or 0
    
    # Attacks today
    attacks_today_query = select(func.count(AttackEvent.id)).where(
        AttackEvent.timestamp >= today_start
    )
    attacks_today_result = await db.execute(attacks_today_query)
    total_attacks_today = attacks_today_result.scalar() or 0
    
    # Attacks this week
    attacks_week_query = select(func.count(AttackEvent.id)).where(
        AttackEvent.timestamp >= week_start
    )
    attacks_week_result = await db.execute(attacks_week_query)
    total_attacks_week = attacks_week_result.scalar() or 0
    
    # Total attacks
    total_attacks_query = select(func.count(AttackEvent.id))
    total_attacks_result = await db.execute(total_attacks_query)
    total_attacks_all = total_attacks_result.scalar() or 0
    
    # Unique attackers today
    unique_today_query = select(func.count(func.distinct(AttackEvent.source_ip))).where(
        AttackEvent.timestamp >= today_start
    )
    unique_today_result = await db.execute(unique_today_query)
    unique_attackers_today = unique_today_result.scalar() or 0
    
    # Unique attackers all time
    unique_all_query = select(func.count(func.distinct(AttackEvent.source_ip)))
    unique_all_result = await db.execute(unique_all_query)
    unique_attackers_all = unique_all_result.scalar() or 0
    
    # Top attack types
    attack_types_query = (
        select(AttackEvent.attack_type, func.count(AttackEvent.id).label("count"))
        .group_by(AttackEvent.attack_type)
        .order_by(text("count DESC"))
        .limit(5)
    )
    attack_types_result = await db.execute(attack_types_query)
    top_attack_types = [
        {"type": row[0], "count": row[1]}
        for row in attack_types_result.fetchall()
    ]
    
    # Top targeted honeypots
    targeted_query = (
        select(
            Honeypot.name,
            Honeypot.type,
            func.count(AttackEvent.id).label("count")
        )
        .join(AttackEvent, AttackEvent.honeypot_id == Honeypot.id)
        .group_by(Honeypot.id)
        .order_by(text("count DESC"))
        .limit(5)
    )
    targeted_result = await db.execute(targeted_query)
    top_targeted_honeypots = [
        {"name": row[0], "type": row[1], "count": row[2]}
        for row in targeted_result.fetchall()
    ]
    
    # Attacks by hour (last 24 hours)
    attacks_by_hour = []
    for i in range(24):
        hour_start = now - timedelta(hours=24-i)
        hour_end = hour_start + timedelta(hours=1)
        
        hour_query = select(func.count(AttackEvent.id)).where(
            and_(
                AttackEvent.timestamp >= hour_start,
                AttackEvent.timestamp < hour_end
            )
        )
        hour_result = await db.execute(hour_query)
        count = hour_result.scalar() or 0
        
        attacks_by_hour.append({
            "hour": hour_start.strftime("%H:00"),
            "timestamp": hour_start.isoformat(),
            "count": count
        })
    
    return DashboardStats(
        active_honeypots=active_honeypots,
        total_attacks_today=total_attacks_today,
        total_attacks_week=total_attacks_week,
        total_attacks_all=total_attacks_all,
        unique_attackers_today=unique_attackers_today,
        unique_attackers_all=unique_attackers_all,
        top_attack_types=top_attack_types,
        top_targeted_honeypots=top_targeted_honeypots,
        attacks_by_hour=attacks_by_hour
    )


@router.get("/attacks-over-time")
async def get_attacks_over_time(
    days: int = Query(7, ge=1, le=90, description="Number of days to analyze"),
    db: AsyncSession = Depends(get_db)
):
    """Get attack counts over time (including today)."""
    now = datetime.utcnow()
    # Start from (days-1) days ago to include today
    start_date = now - timedelta(days=days - 1)

    data = []
    for i in range(days):
        day_start = (start_date + timedelta(days=i)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        day_end = day_start + timedelta(days=1)

        query = select(func.count(AttackEvent.id)).where(
            and_(
                AttackEvent.timestamp >= day_start,
                AttackEvent.timestamp < day_end
            )
        )
        result = await db.execute(query)
        count = result.scalar() or 0

        data.append({
            "date": day_start.strftime("%Y-%m-%d"),
            "count": count
        })

    return {"data": data, "days": days}


@router.get("/geo-distribution", response_model=List[GeoAttackData])
async def get_geo_distribution(
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze"),
    db: AsyncSession = Depends(get_db)
):
    """Get geographic distribution of attacks."""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Get attacks with geo data
    query = (
        select(AttackEvent.geo_location, func.count(AttackEvent.id).label("count"))
        .where(
            and_(
                AttackEvent.timestamp >= start_date,
                AttackEvent.geo_location.isnot(None)
            )
        )
        .group_by(AttackEvent.geo_location)
    )
    
    result = await db.execute(query)
    rows = result.fetchall()
    
    # Aggregate by country
    country_counts = {}
    for geo_data, count in rows:
        if geo_data and isinstance(geo_data, dict):
            country = geo_data.get("country", "Unknown")
            country_code = geo_data.get("country_code", "XX")
            lat = geo_data.get("lat")
            lng = geo_data.get("lng")
            
            if country not in country_counts:
                country_counts[country] = {
                    "country": country,
                    "country_code": country_code,
                    "count": 0,
                    "lat": lat,
                    "lng": lng
                }
            country_counts[country]["count"] += count
    
    # Sort by count and return
    sorted_countries = sorted(
        country_counts.values(),
        key=lambda x: x["count"],
        reverse=True
    )
    
    return [
        GeoAttackData(**data)
        for data in sorted_countries[:50]  # Top 50 countries
    ]


@router.get("/attack-types")
async def get_attack_type_distribution(
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze"),
    db: AsyncSession = Depends(get_db)
):
    """Get distribution of attack types."""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    query = (
        select(AttackEvent.attack_type, func.count(AttackEvent.id).label("count"))
        .where(AttackEvent.timestamp >= start_date)
        .group_by(AttackEvent.attack_type)
        .order_by(text("count DESC"))
    )
    
    result = await db.execute(query)
    data = [
        {"type": row[0], "count": row[1]}
        for row in result.fetchall()
    ]
    
    return {"data": data, "days": days}


@router.get("/credentials-tried")
async def get_credentials_tried(
    limit: int = Query(50, ge=1, le=500, description="Number of credentials to return"),
    db: AsyncSession = Depends(get_db)
):
    """Get most commonly tried credentials."""
    # This requires processing the credentials JSON field
    query = (
        select(AttackEvent.credentials)
        .where(AttackEvent.credentials.isnot(None))
        .order_by(AttackEvent.timestamp.desc())
        .limit(1000)
    )
    
    result = await db.execute(query)
    
    # Count credential pairs
    cred_counts = {}
    for row in result.fetchall():
        creds = row[0]
        if creds and isinstance(creds, dict):
            username = creds.get("username", "")
            password = creds.get("password", "")
            key = f"{username}:{password}"
            cred_counts[key] = cred_counts.get(key, 0) + 1
    
    # Sort and return top credentials
    sorted_creds = sorted(cred_counts.items(), key=lambda x: x[1], reverse=True)[:limit]
    
    data = []
    for cred_pair, count in sorted_creds:
        parts = cred_pair.split(":", 1)
        data.append({
            "username": parts[0],
            "password": parts[1] if len(parts) > 1 else "",
            "count": count
        })
    
    return {"data": data}


@router.get("/honeypot-activity")
async def get_honeypot_activity(
    days: int = Query(7, ge=1, le=30, description="Number of days to analyze"),
    db: AsyncSession = Depends(get_db)
):
    """Get attack activity per honeypot."""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    query = (
        select(
            Honeypot.id,
            Honeypot.name,
            Honeypot.type,
            Honeypot.status,
            func.count(AttackEvent.id).label("attack_count")
        )
        .outerjoin(
            AttackEvent,
            and_(
                AttackEvent.honeypot_id == Honeypot.id,
                AttackEvent.timestamp >= start_date
            )
        )
        .group_by(Honeypot.id)
        .order_by(text("attack_count DESC"))
    )
    
    result = await db.execute(query)
    
    data = [
        {
            "id": str(row[0]),
            "name": row[1],
            "type": row[2].value if row[2] else None,
            "status": row[3].value if row[3] else None,
            "attack_count": row[4] or 0
        }
        for row in result.fetchall()
    ]
    
    return {"data": data, "days": days}


@router.get("/threat-landscape")
async def get_threat_landscape(
    db: AsyncSession = Depends(get_db)
):
    """Get overall threat landscape summary."""
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    yesterday_start = today_start - timedelta(days=1)
    
    # Today's attacks
    today_query = select(func.count(AttackEvent.id)).where(
        AttackEvent.timestamp >= today_start
    )
    today_result = await db.execute(today_query)
    today_attacks = today_result.scalar() or 0
    
    # Yesterday's attacks
    yesterday_query = select(func.count(AttackEvent.id)).where(
        and_(
            AttackEvent.timestamp >= yesterday_start,
            AttackEvent.timestamp < today_start
        )
    )
    yesterday_result = await db.execute(yesterday_query)
    yesterday_attacks = yesterday_result.scalar() or 0
    
    # Calculate change
    if yesterday_attacks > 0:
        change_percent = ((today_attacks - yesterday_attacks) / yesterday_attacks) * 100
    else:
        change_percent = 100 if today_attacks > 0 else 0
    
    # High threat attackers
    high_threat_query = select(func.count(AttackerProfile.id)).where(
        AttackerProfile.threat_score >= 70
    )
    high_threat_result = await db.execute(high_threat_query)
    high_threat_attackers = high_threat_result.scalar() or 0
    
    return {
        "today_attacks": today_attacks,
        "yesterday_attacks": yesterday_attacks,
        "change_percent": round(change_percent, 1),
        "trend": "up" if change_percent > 0 else "down" if change_percent < 0 else "stable",
        "high_threat_attackers": high_threat_attackers
    }

