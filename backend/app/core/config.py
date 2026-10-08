from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    postgres_user: str
    postgres_password: str
    postgres_db: str
    postgres_host: str
    postgres_port: int

    chroma_host: str
    chroma_port: int

    llm_provider: str
    llm_api_key: str
    llm_model: str
    embedding_model: str

    jwt_secret_key: str = Field(min_length=32)
    jwt_algorithm: str
    jwt_expiration_minutes: int
    jwt_refresh_expiration_days: int

    class Config:
        env_file = ".env"

    @property
    def database_url(self) -> str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()
