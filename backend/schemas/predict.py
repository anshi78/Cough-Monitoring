# backend/schemas/predict.py
# Request and response shapes for prediction endpoints
# FastAPI uses these to validate input and generate API docs automatically

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class CoughEvent(BaseModel):
    """A single detected cough event."""
    timestamp_start: float = Field(..., description="Start time in seconds")
    timestamp_end: float = Field(..., description="End time in seconds")
    confidence: float = Field(..., ge=0.0, le=1.0)
    intensity_db: float
    severity: str = Field(..., pattern="^(mild|moderate|severe)$")


class AudioPredictionResponse(BaseModel):
    """Response from audio cough detection endpoint."""
    success: bool
    cough_detected: bool
    cough_count: int
    audio_duration: float
    cough_events: List[CoughEvent]
    model_confidence: float
    processing_time_ms: float
    message: str
    session_id: Optional[int] = Field(None, description="Session ID used to save events")


class SaveEventRequest(BaseModel):
    """Request to manually save a cough event."""
    session_id: int
    timestamp: datetime
    duration_ms: int
    intensity_db: float
    severity: str
    audio_prob: float = 0.0
    detection_source: str = "audio"