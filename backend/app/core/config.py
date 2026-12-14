
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    app_name: str = "Multi-Link Credential Manager"
    environment: str = "development"

    database_url: str = "sqlite:///./app.db"

    jwt_secret: str
    jwt_algorithm: str = "HS256"

    access_token_minutes: int = 30
    access_session_hours: int = 8

    frontend_origins: str = "http://localhost:5173"
    cookie_secure: bool = False

    # Admin bootstrap settings
    bootstrap_admin_name: Optional[str] = None
    bootstrap_admin_email: Optional[str] = None
    bootstrap_admin_password: Optional[str] = None
    bootstrap_admin_name: Optional[str] = None
    bootstrap_admin_email: Optional[str] = None
    bootstrap_admin_password: Optional[str] = None
    bootstrap_admin_reset_password: bool = False

    # Enable password reset from Render environment
    bootstrap_admin_reset_password: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
