"""Claude MCP Apps sandbox origin (`_meta.ui.domain`).

Claude renders MCP App widgets on a dedicated origin of the form
``{sha256(connector_url)[:32]}.claudemcpcontent.com``. The hash covers the exact
connector URL typed into Claude (scheme, host, path and any trailing slash).
Any other value makes Claude refuse to render the widget, so values meant for
other hosts (for example the ChatGPT ``openai/widgetDomain`` origin) are ignored.
"""

from __future__ import annotations

import hashlib
import logging
import re
from urllib.parse import urlparse

CLAUDE_SANDBOX_SUFFIX = ".claudemcpcontent.com"
_CLAUDE_DOMAIN_RE = re.compile(r"^[0-9a-f]{32}\.claudemcpcontent\.com$")

logger = logging.getLogger(__name__)


def compute_claude_widget_domain(server_url: str) -> str:
    """Return the Claude sandbox host for an exact connector URL."""

    digest = hashlib.sha256(server_url.encode("utf-8")).hexdigest()
    return f"{digest[:32]}{CLAUDE_SANDBOX_SUFFIX}"


def is_claude_widget_domain(value: str) -> bool:
    return bool(_CLAUDE_DOMAIN_RE.match(str(value or "").strip().lower()))


def _host_only(value: str) -> str:
    normalized = str(value or "").strip().rstrip("/")
    if not normalized:
        return ""
    parsed = urlparse(normalized)
    if parsed.scheme and parsed.netloc:
        return parsed.netloc.lower()
    return normalized.lower()


def resolve_claude_widget_domain(*, widget_domain: str, public_url: str) -> str:
    """Pick the `_meta.ui.domain` value, or an empty string to omit it.

    Order: an explicit ``*.claudemcpcontent.com`` value, then a value computed
    from the public connector URL. Without either, Claude uses its default
    per-conversation sandbox, which works for this read-only widget.
    """

    explicit = _host_only(widget_domain)
    if is_claude_widget_domain(explicit):
        return explicit
    if explicit:
        logger.warning(
            "MCP_WIDGET_DOMAIN=%s is not a Claude sandbox domain; ignoring it for _meta.ui.domain",
            widget_domain,
        )
    url = str(public_url or "").strip()
    if url:
        return compute_claude_widget_domain(url)
    return ""
