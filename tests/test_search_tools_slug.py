"""Tests for apteka search tool mapping and HTTP contract."""

from __future__ import annotations

import json

import pytest

from app.interfaces.mcp.tools.apteka_urls import resolve_apteka_image_url
from app.interfaces.mcp.tools.search_tools import (
    AptekaSearchRepository,
    _map_product,
    _product_to_dict,
)


def _capturing_urlopen(captured: dict[str, object], payload: object):
    def _fake_urlopen(request, timeout=0):  # type: ignore[no-untyped-def]
        captured["url"] = request.full_url
        captured["headers"] = dict(request.header_items())
        captured["body"] = request.data

        class _Response:
            def __enter__(self):  # type: ignore[no-untyped-def]
                return self

            def __exit__(self, exc_type, exc, tb):  # type: ignore[no-untyped-def]
                return False

            def read(self):  # type: ignore[no-untyped-def]
                return json.dumps(payload).encode("utf-8")

        return _Response()

    return _fake_urlopen


def test_search_tool_maps_slug_from_meta_translations() -> None:
    item = {
        "id": 20859,
        "name": "Citramon U comprimate 240 mg/30 mg/180 mg N10",
        "meta": {
            "translations": {
                "ro": {"slug": "citramon-u-comprimate-240-mg30-mg180-mg-n10-51433"},
                "ru": {"slug": "citramon-u-tab-24030180mg-n10-51433"},
            }
        },
    }

    payload = _product_to_dict(_map_product(item), language="ru")

    assert payload["slug_ro"] == "citramon-u-comprimate-240-mg30-mg180-mg-n10-51433"
    assert payload["slug_ru"] == "citramon-u-tab-24030180mg-n10-51433"


def test_search_tool_prefers_language_specific_name() -> None:
    item = {
        "id": 1,
        "name": "Fallback name",
        "translations": {
            "ro": {"name": "Nume romanesc"},
            "ru": {"name": "Русское название"},
        },
    }

    product = _map_product(item)

    assert _product_to_dict(product, language="ru")["name"] == "Русское название"
    assert _product_to_dict(product, language="ro")["name"] == "Nume romanesc"


def test_search_repository_posts_query_to_apteka_front_api(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APTEKA_BASE_URL", "https://api.apteka.md")
    captured: dict[str, object] = {}

    repository = AptekaSearchRepository(urlopen=_capturing_urlopen(captured, {"items": []}))
    repository.search("парацетамол")

    headers = {key.lower(): value for key, value in captured["headers"].items()}
    assert captured["url"] == "https://api.apteka.md/api/v1/front/search"
    assert json.loads(captured["body"]) == {"query": "парацетамол"}
    assert headers["content-type"] == "application/json"


def test_search_repository_does_not_send_kokiko_market_header() -> None:
    captured: dict[str, object] = {}

    repository = AptekaSearchRepository(urlopen=_capturing_urlopen(captured, {"items": []}))
    repository.search("aspirin")

    headers = {key.lower() for key in captured["headers"]}
    assert "market" not in headers


def test_search_tool_omits_long_description_fields_from_tool_payload() -> None:
    item = {
        "id": 10,
        "name": "Fallback name",
        "translations": {
            "ru": {"name": "Русское имя", "description": "Очень длинное описание"},
            "ro": {"name": "Nume", "description": "Descriere lunga"},
        },
        "description": "Raw description",
    }

    payload = _product_to_dict(_map_product(item), language="ru")

    assert "description_ru" not in payload
    assert "description_ro" not in payload


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("https://stage.apteka.md/media/p/1.png", "https://api.apteka.md/media/p/1.png"),
        ("/media/p/1.png", "https://api.apteka.md/media/p/1.png"),
        ("https://cdn.example/1.png", "https://cdn.example/1.png"),
        (None, None),
    ],
)
def test_resolve_apteka_image_url_uses_media_host(
    monkeypatch: pytest.MonkeyPatch, raw: str | None, expected: str | None
) -> None:
    monkeypatch.delenv("APTEKA_MEDIA_BASE_URL", raising=False)

    assert resolve_apteka_image_url(raw) == expected


def test_search_tool_maps_image_through_media_host(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APTEKA_MEDIA_BASE_URL", raising=False)
    item = {"id": 5, "name": "Aspirin", "images": [{"full": "/media/aspirin.png"}]}

    product = _map_product(item)

    assert product.image_url == "https://api.apteka.md/media/aspirin.png"
