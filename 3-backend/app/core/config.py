from pydantic_settings import BaseSettings
from typing import List, Optional
import os
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    APP_NAME: str = "Smart Agriculture IoT Platform"
    VERSION: str = "2.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    API_V1_STR: str = "/api/v1"
    
    # Security
    SECRET_KEY: str = "your-super-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ALGORITHM: str = "HS256"
    
    # CORS
    ALLOWED_HOSTS: List[str] = ["*"]
    
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:password@localhost:5432/agri_iot"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_PASSWORD: Optional[str] = None
    REDIS_DB: int = 0
    
    # InfluxDB
    INFLUXDB_URL: str = "http://localhost:8086"
    INFLUXDB_TOKEN: str = "your-influxdb-token"
    INFLUXDB_ORG: str = "agri-platform"
    INFLUXDB_BUCKET: str = "sensor_data"
    
    # MQTT
    MQTT_BROKER_HOST: str = "localhost"
    MQTT_BROKER_PORT: int = 8883
    MQTT_USERNAME: str = "agri-platform"
    MQTT_PASSWORD: str = "mqtt-password"
    MQTT_TLS: bool = True
    MQTT_CA_CERT: str = "/etc/ssl/certs/ca-certificates.crt"
    MQTT_CLIENT_CERT: str = "/etc/ssl/certs/client.crt"
    MQTT_CLIENT_KEY: str = "/etc/ssl/certs/client.key"
    
    # The Things Network
    TTN_API_KEY: str = "your-ttn-api-key"
    TTN_APPLICATION_ID: str = "agri-platform"
    TTN_HANDLER_URL: str = "eu1.cloud.thethings.network"
    
    # File Storage
    UPLOAD_DIR: str = "uploads"
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_IMAGE_TYPES: List[str] = ["image/jpeg", "image/png", "image/webp"]
    
    # AI/ML
    MODEL_DIR: str = "models"
    TENSORFLOW_MODEL_PATH: str = "models/pest_detection.tflite"
    PYTORCH_MODEL_PATH: str = "models/growth_stage.pth"
    INFERENCE_TIMEOUT: int = 30
    
    # Monitoring
    SENTRY_DSN: Optional[str] = None
    PROMETHEUS_ENABLED: bool = True
    LOG_LEVEL: str = "INFO"
    
    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    
    # Email
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_TLS: bool = True
    
    # Push Notifications
    FCM_SERVER_KEY: str = ""
    APNS_KEY_ID: str = ""
    APNS_TEAM_ID: str = ""
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_BURST: int = 10
    
    # Pagination
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100
    
    # Cache
    CACHE_TTL: int = 300  # 5 minutes
    CACHE_MAX_SIZE: int = 1000
    
    # WebSocket
    WS_HEARTBEAT_INTERVAL: int = 30
    WS_MAX_CONNECTIONS: int = 1000
    
    # Device Management
    DEVICE_TIMEOUT: int = 600  # 10 minutes
    MAX_DEVICES_PER_FARM: int = 100
    
    # Alert System
    ALERT_COOLDOWN: int = 300  # 5 minutes
    MAX_ALERTS_PER_HOUR: int = 10
    
    # Data Retention
    SENSOR_DATA_RETENTION_DAYS: int = 365
    IMAGE_DATA_RETENTION_DAYS: int = 90
    LOG_RETENTION_DAYS: int = 30
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings"""
    return Settings()


# Global settings instance
settings = get_settings()
