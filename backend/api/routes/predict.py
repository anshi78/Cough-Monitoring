# backend/api/routes/predict.py
# Audio prediction endpoints
# POST /api/v1/predict/audio

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Form
from sqlalchemy.orm import Session as DBSession
from typing import Optional

from backend.database import get_db, CoughEvent, Session
from backend.services.audio_service import AudioService
from backend.schemas.predict import AudioPredictionResponse
from backend.config import settings
from datetime import datetime

router = APIRouter(prefix="/predict", tags=["Predictions"])

# Single instance — model loaded once at startup
audio_service = AudioService()


@router.post("/audio", response_model=AudioPredictionResponse)
async def predict_audio(
    file: UploadFile = File(..., description="Audio file (WAV, MP3, OGG)"),
    session_id: Optional[int] = Form(None),
    save_to_db: bool = Form(True),
    db: DBSession = Depends(get_db)
):
    """
    Detect coughs in an uploaded audio file.

    - Accepts WAV, MP3, OGG, WebM formats
    - Returns list of detected cough events with timestamps
    - Optionally saves results to database
    - Auto-creates a session if none provided and coughs are detected
    """
    # Validate file size
    max_size = settings.max_file_size_mb * 1024 * 1024
    file_bytes = await file.read()

    if len(file_bytes) > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size: {settings.max_file_size_mb}MB"
        )

    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="Empty file uploaded")

    # Process audio
    result = await audio_service.process_audio_file(
        file_bytes, file.filename
    )

    # Save to database if coughs were detected
    if save_to_db and result['success'] and result['cough_count'] > 0:
        # Auto-create a session if none was provided
        used_session_id = session_id
        if not used_session_id:
            session = Session(user_id=1, started_at=datetime.now())
            db.add(session)
            db.commit()
            db.refresh(session)
            used_session_id = session.id
            # Auto-close the session immediately for file uploads
            session.ended_at = datetime.now()
            session.duration_seconds = int(result.get('audio_duration', 0))

        _save_cough_events_to_db(
            db, used_session_id, result['cough_events']
        )

        # Update session totals
        session_obj = db.query(Session).filter(
            Session.id == used_session_id
        ).first()
        if session_obj:
            session_obj.total_coughs = len(session_obj.cough_events)
            db.commit()

        result['session_id'] = used_session_id

    return AudioPredictionResponse(**result)


@router.post("/start-session")
async def start_session(
    db: DBSession = Depends(get_db)
):
    """Start a new monitoring session."""
    session = Session(user_id=1, started_at=datetime.now())
    db.add(session)
    db.commit()
    db.refresh(session)
    return {
        "session_id": session.id,
        "started_at": session.started_at.isoformat(),
        "message": "Session started"
    }


@router.post("/end-session/{session_id}")
async def end_session(
    session_id: int,
    db: DBSession = Depends(get_db)
):
    """End a monitoring session and calculate final stats."""
    session = db.query(Session).filter(Session.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    session.ended_at = datetime.now()
    duration = (session.ended_at - session.started_at).seconds
    session.duration_seconds = duration
    session.total_coughs = len(session.cough_events)

    db.commit()
    return {
        "session_id": session_id,
        "duration_seconds": duration,
        "total_coughs": session.total_coughs,
        "message": "Session ended"
    }


def _save_cough_events_to_db(db, session_id, events):
    """Helper to save detected cough events to database."""
    for event in events:
        db_event = CoughEvent(
            session_id=session_id,
            timestamp=datetime.now(),
            duration_ms=int(
                (event['timestamp_end'] - event['timestamp_start']) * 1000
            ),
            intensity_db=event.get('intensity_db', -20.0),
            severity=event.get('severity', 'mild'),
            audio_prob=event.get('confidence', 0.0),
            detection_source='audio'
        )
        db.add(db_event)
    db.commit()