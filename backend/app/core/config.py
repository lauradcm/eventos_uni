"""Settings de la aplicación, leídas desde variables de entorno (.env)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: str = "development"

    # MongoDB Atlas
    mongodb_uri: str | None = None
    mongodb_db_name: str = "unieventos"

    # Auth
    jwt_secret_key: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30

    # Email (OTP)
    email_provider_api_key: str | None = None
    email_from_address: str = "no-reply@unieventos.app"

    # Verificación de documento
    ocr_mode: str = "mock"  # mock | tesseract

    # Almacenamiento de imágenes
    storage_provider: str = "local"  # local | s3 | cloudinary
    storage_bucket: str | None = None

    # Notificaciones push
    expo_access_token: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
