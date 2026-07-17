# backend/database.py
# Sets up the database connection using SQLAlchemy
# We use SQLite for now (no installation needed)
# Can switch to PostgreSQL later by changing DATABASE_URL in .env

from sqlalchemy import create_engine, Column, Integer, Float, String, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
from backend.config import settings

# Create the database engine
# connect_args is needed for SQLite to work with FastAPI's async nature
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False}
)

# Session factory — each API request gets its own session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class that all database models inherit from
Base = declarative_base()


# ── DATABASE MODELS (Tables) ─────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(200), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship: one user has many sessions
    sessions = relationship("Session", back_populates="user")


class Session(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    started_at = Column(DateTime, default=datetime.utcnow)
    ended_at = Column(DateTime, nullable=True)
    duration_seconds = Column(Integer, default=0)
    total_coughs = Column(Integer, default=0)
    avg_severity = Column(Float, default=0.0)
    notes = Column(String(500), nullable=True)

    # Relationships
    user = relationship("User", back_populates="sessions")
    cough_events = relationship("CoughEvent", back_populates="session")
    env_readings = relationship("EnvReading", back_populates="session")


class CoughEvent(Base):
    __tablename__ = "cough_events"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    duration_ms = Column(Integer, default=0)       # How long the cough lasted
    intensity_db = Column(Float, default=0.0)      # Loudness in decibels
    severity = Column(String(10), default="mild")  # mild/moderate/severe
    audio_prob = Column(Float, default=0.0)        # Audio model confidence
    detection_source = Column(String(20), default="audio")

    # Relationship
    session = relationship("Session", back_populates="cough_events")


class EnvReading(Base):
    __tablename__ = "env_readings"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    aqi = Column(Integer, default=0)
    pm25 = Column(Float, default=0.0)
    pm10 = Column(Float, default=0.0)
    no2 = Column(Float, default=0.0)
    temperature = Column(Float, default=0.0)
    humidity = Column(Integer, default=0)
    weather_desc = Column(String(100), default="")
    city = Column(String(100), default="Kanpur")

    # Relationship
    session = relationship("Session", back_populates="env_readings")


def create_tables():
    """Creates all tables in the database if they don't exist."""
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully.")


def get_db():
    """
    Dependency function for FastAPI.
    Each request gets a fresh database session.
    Session is automatically closed when request ends.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()