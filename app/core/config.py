"""Centralized application settings."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    """Typed application settings loaded from environment and `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    mcp_search_cache_ttl_seconds: float = Field(default=30.0, gt=0)
    mcp_tool_cache_max_entries: int = Field(default=256, gt=0)
    # Exact connector URL entered in Claude, e.g. https://app.idoctor.md/mcp.
    # Used to compute the Claude widget sandbox domain (`_meta.ui.domain`).
    mcp_public_url: str = ""
    # Optional explicit override; only `<hash>.claudemcpcontent.com` values are used.
    mcp_widget_domain: str = ""


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    """Return cached settings singleton for the running process."""

    return AppSettings()
