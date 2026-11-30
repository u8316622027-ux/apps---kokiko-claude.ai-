"""MCP tool registry and serialization helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable
from urllib.parse import urlparse

from app.core.config import get_settings
from app.interfaces.mcp.tools.apteka_urls import get_apteka_base_url, get_apteka_media_base_url
from app.interfaces.mcp.tools.faq_tools import faq_search
from app.interfaces.mcp.tools.search_tools import search_products
from app.interfaces.mcp.widget_domain import resolve_claude_widget_domain

PRODUCTS_WIDGET_TEMPLATE = "ui://widget/products.html"
APTEKA_SITE_ORIGIN = "https://www.apteka.md"


@dataclass(frozen=True, slots=True)
class ToolDefinition:
    """Metadata and callable for an MCP tool."""

    name: str
    description: str
    input_schema: dict[str, Any]
    handler: Callable[[dict[str, Any]], dict[str, Any]]
    output_template: str
    ui: dict[str, Any]
    title: str | None = None
    annotations: dict[str, Any] = field(default_factory=dict)
    tool_invocation: dict[str, str] = field(default_factory=dict)
    visibility: str = "public"


def create_tool_registry() -> dict[str, ToolDefinition]:
    """Create the default tool registry for MCP requests."""
    widget_ui_config = _build_widget_ui_config()

    return {
        "search_products": ToolDefinition(
            name="search_products",
            title="Search products",
            description=(
                "Search the Apteka.md pharmacy catalog in Moldova (medicines, vitamins, "
                "cosmetics, medical devices) by product name, active ingredient or free-text "
                "query. Args: query and optional limit and language (ru or ro). "
                "Returns structuredContent.products and structuredContent.no_results when empty. "
                "Results are shown as interactive product cards with prices in MDL and links "
                "to apteka.md; do not give medical advice beyond the catalog data."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "limit": {"type": "integer", "minimum": 1},
                    "language": {
                        "type": "string",
                        "description": "User language preference (ru or ro).",
                    },
                },
                "required": ["query"],
            },
            handler=_search_products_handler,
            output_template=PRODUCTS_WIDGET_TEMPLATE,
            ui=widget_ui_config,
            annotations={
                "title": "Search products",
                "readOnlyHint": True,
                "openWorldHint": True,
                "destructiveHint": False,
            },
            tool_invocation={
                "invoking": "Searching products...",
                "invoked": "Products found.",
            },
        ),
        "support_knowledge_search": ToolDefinition(
            name="support_knowledge_search",
            title="Search support knowledge",
            description=(
                "Semantic search in the Apteka.md customer support knowledge base: how to "
                "place an order, pharmacy working hours, delivery, payment, the mobile app "
                "and account usage. Args: query and optional limit. "
                "Returns structuredContent.chunks with the matching support entries."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "limit": {"type": "integer", "minimum": 1},
                },
                "required": ["query"],
            },
            handler=_support_knowledge_search_handler,
            output_template="",
            ui=widget_ui_config,
            annotations={
                "title": "Search support knowledge",
                "readOnlyHint": True,
                "openWorldHint": False,
                "destructiveHint": False,
            },
            tool_invocation={
                "invoking": "Searching support knowledge...",
                "invoked": "Support knowledge found.",
            },
        ),
    }


def serialize_tool_definition(tool: ToolDefinition) -> dict[str, Any]:
    ui_domain = str(tool.ui.get("domain") or "").strip()
    ui_csp = tool.ui.get("csp") if isinstance(tool.ui.get("csp"), dict) else {}
    connect_domains = ui_csp.get("connectDomains")
    resource_domains = ui_csp.get("resourceDomains")
    if not isinstance(connect_domains, list):
        connect_domains = []
    if not isinstance(resource_domains, list):
        resource_domains = []
    payload = {
        "name": tool.name,
        "title": tool.title or tool.name,
        "description": tool.description,
        "inputSchema": tool.input_schema,
        "ui": {k: v for k, v in tool.ui.items() if k != "domain" or v},
        "_meta": {
            "ui": {
                "visibility": ["model", "app"],
                **({"domain": ui_domain} if ui_domain else {}),
            },
            "openai/widgetCSP": {
                "connect_domains": list(connect_domains),
                "resource_domains": list(resource_domains),
            },
        },
    }
    if tool.tool_invocation:
        if tool.tool_invocation.get("invoking"):
            payload["_meta"]["openai/toolInvocation/invoking"] = tool.tool_invocation["invoking"]
        if tool.tool_invocation.get("invoked"):
            payload["_meta"]["openai/toolInvocation/invoked"] = tool.tool_invocation["invoked"]
    if tool.output_template:
        payload["_meta"]["ui"]["resourceUri"] = tool.output_template
        payload["outputTemplate"] = tool.output_template
        payload["_meta"]["openai/outputTemplate"] = tool.output_template
    if tool.annotations:
        payload["annotations"] = dict(tool.annotations)
    return payload


def decorate_tool_result(
    tool_name: str, tool: ToolDefinition, result_payload: dict[str, Any]
) -> dict[str, Any]:
    payload = dict(result_payload)

    if tool_name == "search_products":
        products = payload.get("products")
        normalized_products = products if isinstance(products, list) else []
        payload["products"] = normalized_products
        payload["no_results"] = len(normalized_products) == 0

    if tool.output_template:
        payload["widget"] = {
            "open": {
                "template": tool.output_template,
                "replace_previous": True,
                "page": _resolve_widget_page(tool_name),
            },
            "ui": tool.ui,
        }
    return payload


def _resolve_widget_page(tool_name: str) -> str:
    if tool_name == "search_products":
        return "search"
    return "default"


def _build_widget_ui_config() -> dict[str, Any]:
    settings = get_settings()
    widget_domain = resolve_claude_widget_domain(
        widget_domain=str(getattr(settings, "mcp_widget_domain", "") or ""),
        public_url=str(getattr(settings, "mcp_public_url", "") or ""),
    )
    apteka_base_url = get_apteka_base_url()
    resource_domains = [apteka_base_url, get_apteka_media_base_url(), APTEKA_SITE_ORIGIN]
    if widget_domain:
        resource_domains.insert(0, f"https://{widget_domain}")
    return {
        "domain": widget_domain,
        "prefersBorder": True,
        "csp": {
            "connectDomains": [apteka_base_url],
            "resourceDomains": [
                _origin(domain) for domain in dict.fromkeys(resource_domains) if domain
            ],
        },
    }


def _origin(value: str) -> str:
    parsed = urlparse(value)
    if parsed.scheme and parsed.netloc:
        return f"{parsed.scheme}://{parsed.netloc}"
    return value


def _search_products_handler(arguments: dict[str, Any]) -> dict[str, Any]:
    query = str(arguments.get("query", ""))
    limit = int(arguments.get("limit", 10))
    language = arguments.get("language")
    return search_products(query, limit=limit, language=language)


def _support_knowledge_search_handler(arguments: dict[str, Any]) -> dict[str, Any]:
    query = str(arguments.get("query", ""))
    limit_value = arguments.get("limit")
    limit = int(limit_value) if limit_value is not None else None
    return faq_search(query, limit=limit)
