from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql+asyncpg://djen:djen_secret@localhost:5432/djen"
    database_url_sync: str = "postgresql://djen:djen_secret@localhost:5432/djen"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Email
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""

    # Scraper
    scraper_headless: bool = True
    scraper_delay_min: int = 2
    scraper_delay_max: int = 5

    # App
    app_name: str = "DJEN"
    app_env: str = "development"
    app_debug: bool = True
    timezone: str = "America/Sao_Paulo"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
