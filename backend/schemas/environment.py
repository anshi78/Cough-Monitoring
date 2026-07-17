# backend/schemas/environment.py

from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class EnvironmentReading(BaseModel):
    """Current environmental conditions."""
    timestamp: datetime
    aqi: int
    aqi_category: str  # Good/Moderate/Unhealthy etc
    pm25: float
    pm10: float
    no2: float
    temperature: float
    humidity: int
    weather_desc: str
    city: str


class CorrelationResult(BaseModel):
    """Correlation between environmental factor and cough frequency."""
    factor: str
    correlation_coefficient: float
    p_value: float
    interpretation: str
    data_points: int


class EnvironmentCorrelationResponse(BaseModel):
    """All environmental correlations."""
    correlations: List[CorrelationResult]
    strongest_factor: str
    analysis_period_days: int
    total_cough_events: int