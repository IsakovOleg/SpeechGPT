from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "sqlite:///./voice.db"
    jwt_secret: str = Field(min_length=32)
    api_username: str = Field(min_length=1)
    api_password: str = Field(min_length=12)
    token_minutes: int = Field(default=30, ge=1, le=1440)
    model_path: Path = ROOT / "models" / "silero_vad.onnx"
