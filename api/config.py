from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "Spidra"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = "change-me-to-a-random-secret-key"

    # Database
    database_url: str = "postgresql+asyncpg://spidra:spidra@localhost:5432/spidra"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Celery
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # Anthropic
    anthropic_api_key: str = ""

    # Stripe
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""

    # Proxy
    proxy_urls: str = ""

    # Rate Limiting
    rate_limit_default: int = 60
    rate_limit_window: int = 60

    # Playwright
    playwright_timeout: int = 30000

    # Credits per operation
    credits_scrape_httpx: int = 1
    credits_scrape_playwright: int = 5
    credits_scrape_stealth: int = 25
    credits_crawl_per_page: int = 2
    credits_map: int = 1
    credits_llm_extraction: int = 10

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
