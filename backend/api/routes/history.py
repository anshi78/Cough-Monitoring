# backend/api/routes/history.py
# Endpoints for retrieving stored cough history

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session as DBSession
from typing import List, Optional
from datetime import datetime, timedelta

from backend.database import get_db, CoughEvent, Session
from backend.services.analytics_service import AnalyticsService
from backend.schemas.history import (
    SessionResponse, CoughEventResponse,
    CoughStatsResponse, HourlyDataPoint
)

router = APIRouter(prefix="/history", tags=["History"])
analytics = AnalyticsService()


@router.get("/sessions", response_model=List[SessionResponse])
async def get_sessions(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: DBSession = Depends(get_db)
):
    """Get list of monitoring sessions, newest first."""
    sessions = db.query(Session).order_by(
        Session.started_at.desc()
    ).offset(offset).limit(limit).all()

    return sessions


@router.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session(
    session_id: int,
    db: DBSession = Depends(get_db)
):
    """Get details of a specific session."""
    session = db.query(Session).filter(Session.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.get("/sessions/{session_id}/events",
            response_model=List[CoughEventResponse])
async def get_session_events(
    session_id: int,
    db: DBSession = Depends(get_db)
):
    """Get all cough events for a specific session."""
    events = db.query(CoughEvent).filter(
        CoughEvent.session_id == session_id
    ).order_by(CoughEvent.timestamp).all()
    return events


@router.get("/coughs", response_model=List[CoughEventResponse])
async def get_cough_events(
    start_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    severity: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    db: DBSession = Depends(get_db)
):
    """
    Get cough events with optional filters.
    Filter by date range and/or severity level.
    """
    query = db.query(CoughEvent)

    if start_date:
        try:
            start = datetime.fromisoformat(start_date)
            query = query.filter(CoughEvent.timestamp >= start)
        except ValueError:
            raise HTTPException(status_code=400,
                                detail="Invalid start_date format")

    if end_date:
        try:
            end = datetime.fromisoformat(end_date) + timedelta(days=1)
            query = query.filter(CoughEvent.timestamp < end)
        except ValueError:
            raise HTTPException(status_code=400,
                                detail="Invalid end_date format")

    if severity:
        if severity not in ['mild', 'moderate', 'severe']:
            raise HTTPException(status_code=400,
                                detail="severity must be mild/moderate/severe")
        query = query.filter(CoughEvent.severity == severity)

    events = query.order_by(
        CoughEvent.timestamp.desc()
    ).limit(limit).all()

    return events


@router.get("/stats", response_model=CoughStatsResponse)
async def get_stats(
    days: int = Query(7, ge=1, le=90),
    db: DBSession = Depends(get_db)
):
    """Get aggregated cough statistics for the past N days."""
    stats = analytics.get_cough_stats(db, user_id=1, days=days)
    return CoughStatsResponse(**stats)


@router.get("/hourly", response_model=List[HourlyDataPoint])
async def get_hourly_distribution(
    date: Optional[str] = Query(
        None,
        description="Date in YYYY-MM-DD format. Defaults to today."
    ),
    db: DBSession = Depends(get_db)
):
    """Get cough count per hour for a specific date."""
    date_str = date or datetime.now().date().isoformat()
    hourly = analytics.get_hourly_distribution(db, date_str, user_id=1)
    return [HourlyDataPoint(**h) for h in hourly]


@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: int,
    db: DBSession = Depends(get_db)
):
    """Delete a session and all its events."""
    session = db.query(Session).filter(Session.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    db.delete(session)
    db.commit()
    return {"message": f"Session {session_id} deleted"}