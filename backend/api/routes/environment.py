# backend/api/routes/environment.py
# Environmental data endpoints

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session as DBSession
from typing import List
from datetime import datetime, timedelta

from backend.database import get_db, EnvReading, Session
from backend.services.environment_service import EnvironmentService
from backend.services.analytics_service import AnalyticsService
from backend.schemas.environment import (
    EnvironmentReading, EnvironmentCorrelationResponse
)

router = APIRouter(prefix="/environment", tags=["Environment"])

env_service = EnvironmentService()
analytics = AnalyticsService()


@router.get("/current")
async def get_current_environment(lat: float = None, lon: float = None):
    """
    Get current real-time environmental conditions.
    Fetches from WAQI and OpenWeatherMap APIs.
    Cached for 5 minutes to avoid API rate limits.
    """
    data = await env_service.get_current_conditions(lat, lon)
    return data


@router.post("/save")
async def save_env_reading(
    session_id: int,
    db: DBSession = Depends(get_db)
):
    """
    Fetch current env conditions and save to database.
    Call this periodically during a monitoring session.
    """
    data = await env_service.get_current_conditions()

    reading = EnvReading(
        session_id=session_id,
        timestamp=datetime.now(),
        aqi=data.get('aqi', 0),
        pm25=data.get('pm25', 0.0),
        pm10=data.get('pm10', 0.0),
        no2=data.get('no2', 0.0),
        temperature=data.get('temperature', 0.0),
        humidity=data.get('humidity', 0),
        weather_desc=data.get('weather_desc', ''),
        city=data.get('city', 'Unknown')
    )
    db.add(reading)
    db.commit()

    return {"message": "Environmental reading saved", "data": data}


@router.get("/history")
async def get_env_history(
    days: int = Query(7, ge=1, le=30),
    db: DBSession = Depends(get_db)
):
    """Get environmental readings for the past N days."""
    since = datetime.now() - timedelta(days=days)
    readings = db.query(EnvReading).filter(
        EnvReading.timestamp >= since
    ).order_by(EnvReading.timestamp).all()

    return [
        {
            'timestamp': r.timestamp.isoformat(),
            'aqi': r.aqi,
            'pm25': r.pm25,
            'pm10': r.pm10,
            'temperature': r.temperature,
            'humidity': r.humidity,
            'weather_desc': r.weather_desc
        }
        for r in readings
    ]


@router.get("/correlation")
async def get_env_correlation(
    days: int = Query(7, ge=3, le=30),
    db: DBSession = Depends(get_db)
):
    """
    Calculate correlation between environmental factors and cough frequency.
    Requires at least 3 days of both cough and environmental data.
    """
    correlations = analytics.get_env_correlation(db, user_id=1, days=days)

    if not correlations:
        return {
            "message": "Not enough data for correlation analysis",
            "minimum_required": "3 days of both cough and environmental data",
            "correlations": []
        }

    strongest = correlations[0] if correlations else None

    return {
        'correlations': correlations,
        'strongest_factor': strongest['factor'] if strongest else None,
        'analysis_period_days': days,
        'total_cough_events': sum(
            c['data_points'] for c in correlations[:1]
        )
    }