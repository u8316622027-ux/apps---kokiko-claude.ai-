"""Tests for MCP request logging."""

from __future__ import annotations

import json
from io import BytesIO
from urllib.error import HTTPError

import pytest

from app.interfaces.mcp import request_logging
from app.interfaces.mcp.request_logging import SupabaseMcpRequestLogger


def _capturing_urlopen(captured: dict[str, object]):
    def _fake_urlopen(request, timeout=0):  # type: ignore[no-untyped-def]
        captured["url"] = request.full_url
        captured["method"] = request.method
        captured["data"] = request.data
        captured["headers"] = dict(request.header_items())

        class _Response:
            def __enter__(self):  # type: ignore[no-untyped-def]
                return self

            def __exit__(self, exc_type, exc, tb):  # type: ignore[no-untyped-def]
                return False

            def read(self):  # type: ignore[no-untyped-def]
                return b"{}"

        return _Response()

    return _fake_urlopen


def test_supabase_mcp_request_logger_posts_payload() -> None:
    captured: dict[str, object] = {}
    logger = SupabaseMcpRequestLogger(
        base_url="https://supabase.example",
        api_key="test-key",
        urlopen=_capturing_urlopen(captured),
    )

    logger.log_request({"method": "tools/list"}, {"result": {"tools": []}})

    assert captured["url"] == "https://supabase.example/rest/v1/mcp_request_logs"
    assert captured["method"] == "POST"
    assert json.loads(captured["data"]) == [
        {
            "request_payload": {"method": "tools/list"},
            "response_payload": {"result": {"tools": []}},
        }
    ]
    headers = {key.lower(): value for key, value in captured["headers"].items()}
    assert headers["apikey"] == "test-key"
    assert headers["authorization"] == "Bearer test-key"
    assert headers["content-type"] == "application/json"
    assert headers["prefer"] == "return=minimal"


def test_default_logger_table_can_be_overridden_by_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUPABASE_URL", "https://supabase.example")
    monkeypatch.setenv("SUPABASE_KEY", "test-key")
    monkeypatch.setenv("MCP_REQUEST_LOG_TABLE", "mcp_request_logs_claude")
    request_logging._get_default_logger.cache_clear()
    try:
        logger = request_logging._get_default_logger()
        assert logger is not None
        captured: dict[str, object] = {}
        logger._urlopen = _capturing_urlopen(captured)
        logger.log_request({"method": "tools/call"}, None)
    finally:
        request_logging._get_default_logger.cache_clear()

    assert captured["url"] == "https://supabase.example/rest/v1/mcp_request_logs_claude"


def test_supabase_mcp_request_logger_surfaces_http_error() -> None:
    def _fake_urlopen(request, timeout=0):  # type: ignore[no-untyped-def]
        raise HTTPError(
            request.full_url,
            401,
            "Unauthorized",
            hdrs=None,
            fp=BytesIO(b'{"message":"invalid token"}'),
        )

    logger = SupabaseMcpRequestLogger(
        base_url="https://supabase.example",
        api_key="bad-key",
        urlopen=_fake_urlopen,
    )

    with pytest.raises(RuntimeError, match="Supabase log failed: 401 Unauthorized"):
        logger.log_request({"method": "tools/list"}, {"result": {"tools": []}})
