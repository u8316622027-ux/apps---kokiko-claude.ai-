"""Tests for tool descriptor metadata."""

from __future__ import annotations

import pytest

from app.interfaces.mcp import server as mcp_server
from app.interfaces.mcp import tool_registry

WIDGET_URI = "ui://widget/products.html"


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("MCP_WIDGET_DOMAIN", raising=False)
    monkeypatch.delenv("MCP_PUBLIC_URL", raising=False)
    mcp_server._reset_server_caches_for_tests()
    yield
    mcp_server._reset_server_caches_for_tests()


def test_registry_exposes_search_and_support_tools_only() -> None:
    registry = tool_registry.create_tool_registry()

    assert set(registry) == {"search_products", "support_knowledge_search"}


def test_registry_has_no_cart_or_checkout_tools() -> None:
    registry = tool_registry.create_tool_registry()

    for name in registry:
        assert "cart" not in name
        assert "checkout" not in name
        assert "order" not in name


def test_search_descriptor_includes_ui_meta_for_widget() -> None:
    registry = tool_registry.create_tool_registry()
    payload = tool_registry.serialize_tool_definition(registry["search_products"])

    assert payload["outputTemplate"] == WIDGET_URI
    assert payload["_meta"]["openai/outputTemplate"] == WIDGET_URI
    assert payload["_meta"]["ui"]["resourceUri"] == WIDGET_URI
    assert payload["_meta"]["ui"]["visibility"] == ["model", "app"]
    assert payload["_meta"]["openai/widgetCSP"]["connect_domains"]
    assert payload["_meta"]["openai/widgetCSP"]["resource_domains"]


def test_support_descriptor_has_no_widget_resource() -> None:
    registry = tool_registry.create_tool_registry()
    payload = tool_registry.serialize_tool_definition(registry["support_knowledge_search"])

    assert "resourceUri" not in payload["_meta"]["ui"]
    assert "outputTemplate" not in payload
    assert "openai/outputTemplate" not in payload["_meta"]


def test_tool_descriptor_includes_invocation_messages() -> None:
    registry = tool_registry.create_tool_registry()
    payload = tool_registry.serialize_tool_definition(registry["search_products"])

    assert payload["_meta"]["openai/toolInvocation/invoking"]
    assert payload["_meta"]["openai/toolInvocation/invoked"]


@pytest.mark.parametrize("tool_name", ["search_products", "support_knowledge_search"])
def test_tools_are_read_only(tool_name: str) -> None:
    registry = tool_registry.create_tool_registry()
    payload = tool_registry.serialize_tool_definition(registry[tool_name])

    assert payload["annotations"]["readOnlyHint"] is True
    assert payload["annotations"]["destructiveHint"] is False


@pytest.mark.parametrize("custom_registry", [False, True])
def test_tools_list_includes_title_annotation_for_claude_directory(
    custom_registry: bool,
) -> None:
    response = mcp_server.handle_rpc_request(
        {"jsonrpc": "2.0", "id": "title-check", "method": "tools/list"},
        registry=tool_registry.create_tool_registry() if custom_registry else None,
    )

    for tool in response["result"]["tools"]:
        assert tool["annotations"]["title"] == tool["title"]
        assert tool["title"]


def test_search_description_identifies_apteka_without_claiming_a_stage_api() -> None:
    tool = tool_registry.create_tool_registry()["search_products"]

    assert "Apteka.md" in tool.description
    assert "Stage API" not in tool.description
    assert "Kokiko" not in tool.description


def test_widget_ui_config_includes_resource_and_connect_domains() -> None:
    registry = tool_registry.create_tool_registry()
    csp = registry["search_products"].ui["csp"]

    assert "https://api.apteka.md" in csp["connectDomains"]
    assert "https://api.apteka.md" in csp["resourceDomains"]
    assert "https://www.apteka.md" in csp["resourceDomains"]
    assert "https://cdn.jsdelivr.net" not in csp["resourceDomains"]


def test_widget_ui_config_includes_media_domain(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APTEKA_MEDIA_BASE_URL", "https://media.apteka.example")
    mcp_server._reset_server_caches_for_tests()

    csp = tool_registry.create_tool_registry()["search_products"].ui["csp"]

    assert "https://media.apteka.example" in csp["resourceDomains"]


def test_resources_list_includes_mcp_ui_meta() -> None:
    response = mcp_server.handle_rpc_request(
        {"jsonrpc": "2.0", "id": "1", "method": "resources/list"}
    )

    resources = response["result"]["resources"]
    assert [resource["uri"] for resource in resources] == [WIDGET_URI]
    ui_meta = resources[0]["_meta"]["ui"]
    assert ui_meta["prefersBorder"] is True
    assert "https://api.apteka.md" in ui_meta["csp"]["connectDomains"]
    assert resources[0]["mimeType"] == "text/html;profile=mcp-app"


def test_initialize_advertises_mcp_ui_extension() -> None:
    response = mcp_server.handle_rpc_request({"jsonrpc": "2.0", "id": "1", "method": "initialize"})

    capabilities = response["result"]["capabilities"]
    assert capabilities["extensions"]["io.modelcontextprotocol/ui"]["mimeTypes"] == [
        "text/html;profile=mcp-app"
    ]
    assert response["result"]["serverInfo"]["name"] == "apteka-mcp"
