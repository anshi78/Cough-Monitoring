# backend/schemas/history.py

from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class SessionCreate(BaseModel):
    """Request to create a new monitoring session."""
    user_id: int = 1  # Default user for now
    notes: Optional[str] = None


class SessionResponse(BaseModel):
    """A monitoring session."""
    id: int
    user_id: int
    started_at: datetime
    ended_at: Optional[datetime]
    duration_seconds: int
    total_coughs: int
    avg_severity: float
    notes: Optional[str]

    class Config:
        from_attributes = True


class CoughEventResponse(BaseModel):
    """A single cough event from history."""
    id: int
    session_id: int
    timestamp: datetime
    duration_ms: int
    intensity_db: float
    severity: str
    audio_prob: float
    detection_source: str

    class Config:
        from_attributes = True


class CoughStatsResponse(BaseModel):
    """Aggregated cough statistics."""
    total_coughs: int
    avg_coughs_per_hour: float
    peak_hour: Optional[int]
    most_common_severity: str
    avg_intensity_db: float
    trend: str  # increasing/decreasing/stable


class HourlyDataPoint(BaseModel):
    """Cough count for a specific hour."""
    hour: int
    cough_count: int
    avg_intensity: float