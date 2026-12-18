from __future__ import annotations

from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    APP_NAME: str = "StockUp AI"
    APP_ENV: str = "development"
    DEBUG: bool = True

    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    DATABASE_URL: str = f"sqlite:///{(ROOT_DIR / 'backend' / 'stockup.db').as_posix()}"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"
    MAX_UPLOAD_SIZE_MB: int = 10

    OCR_ENGINE: str = "auto"
    TESSERACT_CMD: str = ""

    DATA_DIR: Path = ROOT_DIR / "data" / "synthetic"
    SAMPLE_INVOICES_DIR: Path = ROOT_DIR / "data" / "sample_invoices"
    MODEL_DIR: Path = ROOT_DIR / "ml" / "models"
    UPLOAD_DIR: Path = ROOT_DIR / "backend" / "uploads"

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
