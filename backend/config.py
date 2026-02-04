"""Configuration management for the learning agent backend."""

from pydantic_settings import BaseSettings
from functools import lru_cache
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # API Keys
    anthropic_api_key: str = ""
    apify_api_token: str = ""

    # Apify Actor IDs (user-specific actors)
    apify_youtube_actor: str = "h7sDV53CddomktSi5"
    apify_reddit_actor: str = "oAuCIx3ItNrs2okjQ"
    apify_google_actor: str = "nFJndFXA5zjCTuudP"
    apify_web_actor: str = "moJRLRc85AitArpNN"

    # Database paths
    sqlite_db_path: str = "./data/conversations.db"
    chroma_db_path: str = "./data/chroma"

    # Claude settings
    claude_model: str = "claude-sonnet-4-20250514"
    max_tokens: int = 4096

    # Search settings
    max_sources_per_type: int = 5
    max_total_sources: int = 15

    # Frontend URL for CORS
    frontend_url: str = "http://localhost:3000"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
