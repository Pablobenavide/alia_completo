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

    # Integración multi-tenant, CORS y rate limiting público
    ORGANIZATION_ID: str = "550e8400-e29b-41d4-a716-446655440000"
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"
    PUBLIC_PQRS_RATE_LIMIT: int = 10
    PUBLIC_PQRS_RATE_LIMIT_WINDOW_SECONDS: int = 60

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
        extra="ignore",
    )


settings = Settings()
