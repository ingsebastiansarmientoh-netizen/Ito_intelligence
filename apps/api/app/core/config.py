"""Configuración por variables de entorno. Ningún secreto tiene valor por defecto."""

from functools import lru_cache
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

    @model_validator(mode="after")
    def _production_guards(self) -> "Settings":
        if self.environment in ("staging", "production") and not self.cookie_secure:
            raise ValueError("ITO_COOKIE_SECURE debe ser true fuera de desarrollo")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
