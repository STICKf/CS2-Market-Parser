from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    API_BASE_URL: str
    API_SECRET_KEY: str
    DATABASE_URL: str
    COLLECTOR_CONCURRENCY: int

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="UTF-8",
        extra="ignore"
    )

settings = Settings()