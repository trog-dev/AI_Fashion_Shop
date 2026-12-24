from functools import lru_cache
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from app.services.embedding_assets import DEFAULT_MODEL_DIR, DEFAULT_CACHE_PATH
ROOT = Path(__file__).resolve().parents[3]
class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://fashion:local_fashion_password@localhost:5440/fashion"
    jwt_secret_key: str = Field(min_length=32)
    access_token_expire_minutes: int = 60
    llm_url: str = "http://127.0.0.1:8010"
    llm_token: str = Field(min_length=32)
    upload_dir: Path = ROOT / "uploads"
    embedding_model_dir: Path = DEFAULT_MODEL_DIR
    embedding_cache_path: Path = DEFAULT_CACHE_PATH
    embedding_threads: int = Field(default=2, ge=1, le=8)
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
@lru_cache
def get_settings():
    return Settings()
