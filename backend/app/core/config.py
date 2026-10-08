from pydantic_settings import BaseSettings;

class Settings(BaseSettings):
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

    jwt_secret_key: str
    jwt_algorithm: str
    jwt_expiration_minutes: int
    jwt_refresh_expiration_days: int

    class Config:
        env_file = ".env"

    @property
    def database_url(self) -> str:
        return(
            f"postgresql://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

settings = Settings()
