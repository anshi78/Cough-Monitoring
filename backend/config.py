# backend/config.py
# This file loads all settings from the .env file
# and makes them available throughout the backend

from pydantic_settings import BaseSettings
from pathlib import Path

# Root directory of the project
ROOT_DIR = Path(__file__).parent.parent


class Settings(BaseSettings):
    """
    All application settings loaded from .env file.
    Pydantic automatically reads from environment variables.
    """

    # API Keys
    waqi_api_token: str = ""
    openweather_api_key: str = ""
    iqair_api_key: str = ""

    # Database
    database_url: str = "sqlite:///./cough_monitor.db"

    # App
    app_name: str = "Cough Monitor"
    app_version: str = "1.0.0"
    debug: bool = True

    # File Upload
    upload_dir: str = "uploads"
    max_file_size_mb: int = 100

    # Location for AQI
    default_city: str = "Kanpur"
    default_lat: float = 26.4499
    default_lon: float = 80.3319

    # Model paths
    audio_model_path: str = str(ROOT_DIR / "saved_models" / "audio" / "best_model.pth")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Single instance used everywhere
settings = Settings()