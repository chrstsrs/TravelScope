from pydantic_settings import BaseSettings
from pydantic import field_validator
import os


class Settings(BaseSettings):
    app_name: str = "TravelScope"
    app_env: str = "dev"  # dev|prod
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    postgres_host: str = "postgres"
    postgres_port: int = 5432
    postgres_db: str = "travelscope"
    postgres_user: str = "travelscope"
    postgres_password: str = "supersecret"

    db_pool_size: int = 10
    db_pool_timeout: int = 30

    database_url: str | None = None
    redis_url: str = "redis://redis:6379/0"

    @field_validator("database_url", mode="before")
    @classmethod
    def assemble_db_url(cls, v):
        if v:
            return v
        host = os.getenv("POSTGRES_HOST", "postgres")
        port = os.getenv("POSTGRES_PORT", "5432")
        db = os.getenv("POSTGRES_DB", "travelscope")
        user = os.getenv("POSTGRES_USER", "travelscope")
        pwd = os.getenv("POSTGRES_PASSWORD", "supersecret")
        return f"postgresql+psycopg2://{user}:{pwd}@{host}:{port}/{db}"


settings = Settings(_env_file=".env", _env_file_encoding="utf-8")
