from functools import lru_cache
from typing import List

from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    
    
    # App
    model_config = ConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="allow"  # Allow any extra environment variables from .env
    )
 
    # App
    APP_ENV: str = "development"
    DEBUG: bool = True
    ENVIRONMENT: str = "DEV"

    # CORS
    ALLOWED_ORIGINS: List[str] = ["*"]   # Override in .env for production

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str  = "kafka:9092"
    INPUT_TOPIC:             str  = "input.text"
    OUTPUT_TOPIC:            str  = "output.text"
    KAFKA_ENABLED:           bool = True

    # Database
    # DB_TYPE:            str = "mysql"   # mysql | postgres | oracle | sqlserver
    # DB_HOST:            str = "localhost"
    # DB_PORT:            int = 3306
    # DB_NAME:            str = "fusion"
    # DB_USERNAME:        str = "root"
    # DB_PASSWORD:        str = "root"
    # DB_CONNECT_TIMEOUT: int = 10
    # DB_POOL_SIZE:       int = 5

    # Admin JWT
    SECRET_KEY:                  str = "change-me"
    ALGORITHM:                   str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS:   int = 7

    # AWS (boto3 reads automatically)
    AWS_ACCESS_KEY_ID:     str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_DEFAULT_REGION:    str = "us-east-1"

    #class Config:
    #    env_file = ".env"       # root level — where uvicorn is run from


@lru_cache()
def get_settings() -> Settings:
    return Settings()