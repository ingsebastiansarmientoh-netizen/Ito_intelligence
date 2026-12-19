"""Configuración por variables de entorno. Ningún secreto tiene valor por defecto."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ITO_", env_file=".env", extra="ignore")

    environment: Literal["development", "test", "staging", "production"] = "development"

    # Conexión de la aplicación: rol SIN privilegios de owner, para que RLS aplique.
    database_url: SecretStr = Field(
        ..., description="postgresql+psycopg://ito_app:...@host/db (rol de aplicación)"
    )

    session_cookie_name: str = "ito_session"
    csrf_cookie_name: str = "ito_csrf"
    csrf_header_name: str = "X-ITO-CSRF"
    session_ttl_hours: int = Field(default=12, ge=1, le=72)
    cookie_secure: bool = True

    login_max_failures: int = Field(default=5, ge=3)
    login_window_minutes: int = Field(default=15, ge=1)
    invitation_ttl_hours: int = Field(default=72, ge=1, le=168)

    # Documentos (DOC-01). Solo existe almacenamiento local; Blob Storage llega con OPS-01.
    storage_backend: Literal["local"] = "local"
    storage_local_path: Path = Path("var/storage")
    document_max_bytes: int = Field(default=50 * 1024 * 1024, ge=1, le=512 * 1024 * 1024)
    # "required": todo archivo queda en cuarentena hasta que un escáner lo libere (DOC-02).
    # "none": se publica sin escaneo y queda marcado "not_scanned". Solo desarrollo y pruebas.
    document_scan_mode: Literal["required", "none"] = "required"

    @model_validator(mode="after")
    def _production_guards(self) -> "Settings":
        if self.environment in ("staging", "production") and not self.cookie_secure:
            raise ValueError("ITO_COOKIE_SECURE debe ser true fuera de desarrollo")
        if self.environment in ("staging", "production") and self.document_scan_mode == "none":
            raise ValueError("ITO_DOCUMENT_SCAN_MODE=none solo se permite en desarrollo o pruebas")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
