"""Claude MCP Apps sandbox domain (`_meta.ui.domain`) resolution."""

from __future__ import annotations

import pytest

from app.interfaces.mcp import server as mcp_server
from app.interfaces.mcp import tool_registry
from app.interfaces.mcp.widget_domain import (
    compute_claude_widget_domain,
    is_claude_widget_domain,
    resolve_claude_widget_domain,
)

# Reference value published in Claude's MCP Apps documentation.
DOCS_URL = "https://example.com/mcp"
DOCS_DOMAIN = "c3d80a4ed901ee05b21755a88273b4a4.claudemcpcontent.com"


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("MCP_WIDGET_DOMAIN", raising=False)
    monkeypatch.delenv("MCP_PUBLIC_URL", raising=False)
    mcp_server._reset_server_caches_for_tests()
    yield
    mcp_server._reset_server_caches_for_tests()


def test_compute_matches_claude_documentation_example() -> None:
    assert compute_claude_widget_domain(DOCS_URL) == DOCS_DOMAIN


def test_compute_is_sensitive_to_trailing_slash() -> None:
    assert compute_claude_widget_domain(DOCS_URL + "/") != DOCS_DOMAIN


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (DOCS_DOMAIN, True),
        ("https://app.idoctor.md", False),
        ("app.idoctor.md", False),
        ("xyz.claudemcpcontent.com", False),
        ("", False),
    ],
)
def test_is_claude_widget_domain(value: str, expected: bool) -> None:
    assert is_claude_widget_domain(value) is expected


def test_resolve_prefers_explicit_claude_domain() -> None:
    explicit = "https://88cb203764ae3f91ef30fbac4037b49a.claudemcpcontent.com/"
    assert (
        resolve_claude_widget_domain(widget_domain=explicit, public_url=DOCS_URL)
        == "88cb203764ae3f91ef30fbac4037b49a.claudemcpcontent.com"
    )


def test_resolve_ignores_openai_style_domain_and_uses_public_url() -> None:
    # The ChatGPT deployment used MCP_WIDGET_DOMAIN=https://app.idoctor.md.
    # Claude rejects such a value, so it must never reach `_meta.ui.domain`.
    assert (
        resolve_claude_widget_domain(widget_domain="https://app.idoctor.md", public_url=DOCS_URL)
        == DOCS_DOMAIN
    )


def test_resolve_returns_empty_without_configuration() -> None:
    assert resolve_claude_widget_domain(widget_domain="https://app.idoctor.md", public_url="") == ""


def test_registry_computes_domain_from_public_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MCP_PUBLIC_URL", DOCS_URL)
    mcp_server._reset_server_caches_for_tests()

    ui_config = tool_registry.create_tool_registry()["search_products"].ui

    assert ui_config["domain"] == DOCS_DOMAIN
    assert f"https://{DOCS_DOMAIN}" in ui_config["csp"]["resourceDomains"]


def test_resources_read_never_exposes_openai_domain_to_claude(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("MCP_WIDGET_DOMAIN", "https://app.idoctor.md")
    mcp_server._reset_server_caches_for_tests()

    response = mcp_server.handle_rpc_request(
        {
            "jsonrpc": "2.0",
            "id": "1",
            "method": "resources/read",
            "params": {"uri": "ui://widget/products.html"},
        }
    )

    ui_meta = response["result"]["contents"][0]["_meta"]["ui"]
    assert "domain" not in ui_meta
    assert "https://www.apteka.md" in ui_meta["csp"]["resourceDomains"]


def test_resources_read_exposes_computed_domain(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MCP_PUBLIC_URL", DOCS_URL)
    mcp_server._reset_server_caches_for_tests()

    response = mcp_server.handle_rpc_request(
        {
            "jsonrpc": "2.0",
            "id": "1",
            "method": "resources/read",
            "params": {"uri": "ui://widget/products.html"},
        }
    )

    assert response["result"]["contents"][0]["_meta"]["ui"]["domain"] == DOCS_DOMAIN
