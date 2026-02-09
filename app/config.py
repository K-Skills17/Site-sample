"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from .env file."""

    # Supabase
    supabase_url: str = Field(..., description="Supabase project URL")
    supabase_key: str = Field(..., description="Supabase service role key")

    # Anthropic
    anthropic_api_key: str = Field(..., description="Anthropic API key")

    # Rate Limiting
    max_concurrent_requests: int = Field(default=3, description="Max parallel enrichments")
    enrichment_delay_seconds: float = Field(default=2.0, description="Delay between requests")
    max_retries: int = Field(default=3, description="Max retry attempts for API calls")

    # Feature Flags
    enable_cnpj_validation: bool = Field(default=True, description="Enable CNPJ lookup")
    enable_website_scraping: bool = Field(default=True, description="Enable website analysis")
    enable_social_discovery: bool = Field(default=False, description="Enable social media discovery")
    enable_competitor_analysis: bool = Field(default=False, description="Enable competitor analysis")

    # Logging
    log_level: str = Field(default="INFO", description="Log level")

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
    }


def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
