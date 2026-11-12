from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
ENV_FILE = BASE_DIR / ".env"

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE) if ENV_FILE.exists() else ".env",
        extra="ignore",
    )

    postgres_user: str
    postgres_password: str
    postgres_db: str
    postgres_host: str
    postgres_port: int
    external_data_database_url: str | None = None

    chroma_host: str
    chroma_port: int

    llm_provider: str
    llm_api_key: str
    llm_model: str = "gpt-4o"
    embedding_model: str

    jwt_secret_key: str = Field(min_length=32)
    jwt_algorithm: str
    jwt_expiration_minutes: int
    jwt_refresh_expiration_hours: int
    password_reset_mvp_enabled: bool = False
    cors_origins: str = Field(
        default=(
            "http://localhost:5173,http://127.0.0.1:5173,"
            "http://localhost:5174,http://127.0.0.1:5174,"
            "http://localhost:3000,http://127.0.0.1:3000,"
            "http://localhost:8001,http://127.0.0.1:8001,"
            "http://localhost:8002,http://127.0.0.1:8002"
        )
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip() and origin.strip() != "*"
        ]
    password_reset_mvp_token: str = "123456"
    password_reset_token_expiration_minutes: int = 15

    # Configuración de Servidor de Correo (SMTP)
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str = "noreply@agente-pqr.com"
    smtp_from_name: str = "Asistente PQR - ALIA"
    smtp_use_tls: bool = True
    smtp_use_ssl: bool = False
    smtp_timeout_seconds: float = 10.0

    event_worker_concurrency: int = Field(default=4, ge=1, le=32)
    event_worker_poll_interval_seconds: float = Field(default=0.5, gt=0)
    event_worker_max_attempts: int = Field(default=5, ge=1, le=20)
    llm_timeout_seconds: float = Field(default=120, gt=0, le=600)
    llm_max_retries: int = Field(default=3, ge=1, le=10)

    # Configuración de integración con Módulo PQRS
    pqrs_api_base_url: str = Field(default="http://localhost:8000")
    pqrs_service_token: str | None = None
    pqrs_polling_interval_seconds: float = Field(default=30.0, gt=0)
    pqrs_polling_enabled: bool = False
    pqrs_http_timeout_seconds: float = Field(default=10.0, gt=0, le=120)
    pqrs_http_max_retries: int = Field(default=3, ge=0, le=10)

    @property
    def database_url(self) -> str:
        host = self.postgres_host.strip()
        if host == "localhost":
            host = "127.0.0.1"
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def external_data_url(self) -> str:
        return self.external_data_database_url or self.database_url

settings = Settings()
