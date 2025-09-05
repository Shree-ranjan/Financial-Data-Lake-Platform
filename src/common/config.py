"""Configuration management for the financial data lake platform."""

import os
from functools import lru_cache
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class DatabaseSettings(BaseSettings):
    """Database configuration settings."""
    
    url: str = Field(default="postgresql://user:password@localhost:5432/financial_data_lake")
    pool_size: int = Field(default=10)
    max_overflow: int = Field(default=20)
    echo: bool = Field(default=False)
    
    class Config:
        env_prefix = "DATABASE_"


class RedisSettings(BaseSettings):
    """Redis configuration settings."""
    
    url: str = Field(default="redis://localhost:6379/0")
    max_connections: int = Field(default=10)
    socket_timeout: float = Field(default=5.0)
    
    class Config:
        env_prefix = "REDIS_"


class DataLakeSettings(BaseSettings):
    """Data lake configuration settings."""
    
    bucket: str = Field(default="financial-data-lake")
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    aws_region: str = Field(default="us-east-1")
    local_storage_path: str = Field(default="./data")
    
    class Config:
        env_prefix = "DATA_LAKE_"


class APIKeySettings(BaseSettings):
    """External API keys configuration."""
    
    alpha_vantage_api_key: Optional[str] = None
    financial_modeling_prep_api_key: Optional[str] = None
    news_api_key: Optional[str] = None
    twitter_bearer_token: Optional[str] = None
    
    class Config:
        env_prefix = ""


class KafkaSettings(BaseSettings):
    """Kafka configuration settings."""
    
    bootstrap_servers: str = Field(default="localhost:9092")
    topic_market_data: str = Field(default="market-data")
    topic_news: str = Field(default="news-feed")
    topic_social: str = Field(default="social-data")
    consumer_group: str = Field(default="financial-data-consumers")
    
    class Config:
        env_prefix = "KAFKA_"


class APISettings(BaseSettings):
    """API server configuration settings."""
    
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)
    secret_key: str = Field(default="your-super-secret-key-change-this-in-production")
    access_token_expire_minutes: int = Field(default=30)
    cors_origins: List[str] = Field(default=["*"])
    
    class Config:
        env_prefix = "API_"


class MonitoringSettings(BaseSettings):
    """Monitoring and observability settings."""
    
    prometheus_port: int = Field(default=9090)
    grafana_port: int = Field(default=3000)
    log_level: str = Field(default="INFO")
    sentry_dsn: Optional[str] = None
    
    class Config:
        env_prefix = "MONITORING_"


class ProcessingSettings(BaseSettings):
    """Data processing configuration settings."""
    
    max_workers: int = Field(default=4)
    batch_size: int = Field(default=1000)
    retry_attempts: int = Field(default=3)
    retry_delay: float = Field(default=1.0)
    processing_schedule: str = Field(default="0 */6 * * *")  # Every 6 hours
    
    class Config:
        env_prefix = "PROCESSING_"


class Settings(BaseSettings):
    """Main application settings."""
    
    # Environment
    debug: bool = Field(default=False)
    testing: bool = Field(default=False)
    environment: str = Field(default="development")
    
    # Component settings
    database: DatabaseSettings = DatabaseSettings()
    redis: RedisSettings = RedisSettings()
    data_lake: DataLakeSettings = DataLakeSettings()
    api_keys: APIKeySettings = APIKeySettings()
    kafka: KafkaSettings = KafkaSettings()
    api: APISettings = APISettings()
    monitoring: MonitoringSettings = MonitoringSettings()
    processing: ProcessingSettings = ProcessingSettings()
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()


# Global settings instance
settings = get_settings()