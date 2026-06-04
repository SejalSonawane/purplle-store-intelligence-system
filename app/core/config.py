"""
Application configuration loaded from environment variables / .env file.

Uses pydantic-settings for validation and type coercion.
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Application
    app_name: str = "Store Intelligence System"
    app_version: str = "0.1.0"
    debug: bool = False

    # Database
    database_url: str = "sqlite:///./store_intelligence.db"

    # Camera registry
    cameras: dict = {
        "CAM1": "Skincare area",
        "CAM2": "Makeup area",
        "CAM3": "Entrance",
        "CAM4": "Staff room",
        "CAM5": "Billing counter",
    }

    # Anomaly thresholds
    loitering_threshold_seconds: int = 120
    overcrowd_threshold_count: int = 20

    class Config:
        env_file = ".env"


settings = Settings()
