from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Ticket Intelligent Triage API"
    API_V1_STR: str = "/api/v1"

    DATABASE_URL: str
    
    AI_PROVIDER: str = "openai"
    OPENAI_API_KEY: str
    AI_MODEL_NAME: str
    AI_BASE_URL: str | None = None
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    JWT_REFRESH_SECRET_KEY: str
    JWT_REFRESH_EXPIRE_DAYS: int = 7

    # Integración con el módulo del compañero
    COMPANERO_API_URL: str = ""
    COMPANERO_API_KEY: str = ""
    COMPANERO_API_TIMEOUT_SECONDS: int = 5
    COMPANERO_API_ENABLED: bool = False
    ORGANIZATION_ID: str = "550e8400-e29b-41d4-a716-446655440000"
    CORS_ORIGINS: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:5174,http://127.0.0.1:5174,"
        "http://localhost:3000,http://127.0.0.1:3000,"
        "http://localhost:8001,http://127.0.0.1:8001,"
        "http://localhost:8002,http://127.0.0.1:8002"
    )
    POSTGRES_USER: str = ""
    POSTGRES_PASSWORD: str = ""
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "pqr_asistente"

    @property
    def cors_origins_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip() and origin.strip() != "*"
        ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()