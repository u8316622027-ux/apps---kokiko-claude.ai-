"""Shared apteka endpoint URL builders."""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from app.core.env import read_env_file_value

ENV_FILE_PATH = Path(__file__).resolve().parents[4] / ".env"
APTEKA_SITE_URL = "https://www.apteka.md"
_APTEKA_HOSTS = {"stage.apteka.md", "api.apteka.md", "www.apteka.md"}


def get_apteka_media_base_url() -> str:
    """Product media can stay on production while order APIs use stage."""
    raw = str(os.getenv("APTEKA_MEDIA_BASE_URL", "")).strip()
    if not raw:
        raw = read_env_file_value("APTEKA_MEDIA_BASE_URL", env_path=ENV_FILE_PATH).strip()
    return (raw or "https://api.apteka.md").rstrip("/")


def resolve_apteka_image_url(value: str | None) -> str | None:
    if not value:
        return value
    parsed = urlsplit(value)
    apteka_host = parsed.hostname in _APTEKA_HOSTS
    relative = not parsed.scheme and not parsed.netloc and value.startswith("/")
    if (apteka_host or relative) and parsed.path.startswith(("/media/", "/assets/images/")):
        media = urlsplit(get_apteka_media_base_url())
        return urlunsplit((media.scheme, media.netloc, parsed.path, parsed.query, parsed.fragment))
    return value


def build_product_page_url(slug: str | None, language: str) -> str:
    """Public product page on apteka.md (same format the widget uses)."""
    lang = "ro" if str(language or "").lower().startswith("ro") else "ru"
    normalized_slug = str(slug or "").strip()
    if not normalized_slug:
        return f"{APTEKA_SITE_URL}/{lang}"
    return f"{APTEKA_SITE_URL}/{lang}/product/{normalized_slug}"


def get_apteka_base_url() -> str:
    raw = str(os.getenv("APTEKA_BASE_URL", "")).strip()
    if raw:
        return raw.rstrip("/")
    from_file = read_env_file_value("APTEKA_BASE_URL", env_path=ENV_FILE_PATH).strip()
    if from_file:
        return from_file.rstrip("/")
    raise RuntimeError("APTEKA_BASE_URL is required and must be set in env or .env")


def build_front_url(path: str) -> str:
    normalized_path = path if path.startswith("/") else f"/{path}"
    return f"{get_apteka_base_url()}/api/v1/front{normalized_path}"


def build_api_url(path: str) -> str:
    normalized_path = path if path.startswith("/") else f"/{path}"
    return f"{get_apteka_base_url()}{normalized_path}"
