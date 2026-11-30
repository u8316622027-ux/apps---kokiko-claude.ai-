"""Tests for the products widget template (Apteka design, Claude MCP Apps host)."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

WIDGET_DIR = Path("app/widgets")


def _read_products_bundle_text() -> str:
    html_path = WIDGET_DIR / "products.html"
    html_text = html_path.read_text(encoding="utf-8")
    bundle_parts = [html_text]
    for css_rel_path in re.findall(r'href="(\./styles/[^"]+\.css)"', html_text):
        bundle_parts.append(
            (html_path.parent / css_rel_path.removeprefix("./")).read_text(encoding="utf-8")
        )
    for js_rel_path in re.findall(r'src="(\./scripts/[^"]+\.js)"', html_text):
        bundle_parts.append(
            (html_path.parent / js_rel_path.removeprefix("./")).read_text(encoding="utf-8")
        )
    return "\n".join(bundle_parts)


class WidgetTemplateTests(unittest.TestCase):
    def test_products_template_shell_is_present(self) -> None:
        template_text = (WIDGET_DIR / "products.html").read_text(encoding="utf-8")
        self.assertIn('data-widget-shell="search_products"', template_text)
        self.assertNotIn("alpinejs", template_text)

    def test_products_template_has_toolbar_and_carousel(self) -> None:
        template_text = _read_products_bundle_text()
        self.assertIn('class="search-toolbar"', template_text)
        self.assertIn('class="toolbar-actions"', template_text)
        self.assertIn('class="product-track"', template_text)
        self.assertIn('class="carousel-arrow-wrap left"', template_text)
        self.assertIn('class="carousel-arrow-wrap right"', template_text)

    def test_products_template_uses_apteka_branding(self) -> None:
        template_text = _read_products_bundle_text()
        # apteka.md serves its logo with `Cross-Origin-Resource-Policy: same-origin`,
        # so it cannot be hot-linked from the Claude sandbox; it must be inlined.
        self.assertNotIn("icons/SmallLogo.svg", template_text)
        self.assertIn('class="search-logo-text"', template_text)
        self.assertIn("--apteka-bg-toolbar", template_text)
        self.assertNotIn("kokiko", template_text.lower())

    def test_products_template_has_language_and_theme_toggles(self) -> None:
        template_text = _read_products_bundle_text()
        self.assertIn('id="products-language-toggle"', template_text)
        self.assertIn('id="products-theme-toggle"', template_text)
        self.assertIn("toggleLanguage", template_text)
        self.assertIn("toggleTheme", template_text)

    def test_products_template_has_apteka_support_contacts(self) -> None:
        template_text = _read_products_bundle_text()
        self.assertIn('id="products-support-button"', template_text)
        self.assertIn('id="products-support-layer"', template_text)
        self.assertIn('id="products-support-close"', template_text)
        self.assertIn("viber://pa?chatURI=aptekamd_bot", template_text)
        self.assertIn("https://t.me/aptekamd_bot", template_text)
        self.assertIn("https://www.facebook.com/aptekamd/", template_text)
        self.assertIn("tel:+37322802000", template_text)

    def test_products_template_renders_buy_links_to_apteka(self) -> None:
        template_text = _read_products_bundle_text()
        self.assertIn("buy-link", template_text)
        self.assertIn('target="_blank"', template_text)
        self.assertIn('rel="noopener noreferrer"', template_text)
        self.assertIn('const SITE_BASE_URL = "https://www.apteka.md";', template_text)
        self.assertNotIn("www.kokiko.md", template_text)

    def test_products_template_removes_cart_and_checkout_ui(self) -> None:
        template_text = _read_products_bundle_text()
        for marker in (
            "products-cart-button",
            "products-cart-panel",
            "products-cart-layer",
            "products-checkout",
            "products-cart-toast",
            "add-to-cart",
            "products-api.js",
            "ensureCartSession",
        ):
            self.assertNotIn(marker, template_text, marker)

    def test_products_template_includes_empty_state_copy(self) -> None:
        template_text = _read_products_bundle_text()
        self.assertIn("product-card--empty", template_text)
        self.assertIn("Товар не найден", template_text)
        self.assertIn("Produsul nu a fost găsit", template_text)

    def test_products_template_localizes_static_copy(self) -> None:
        template_text = _read_products_bundle_text()
        self.assertIn("Искать по всем категориям", template_text)
        self.assertIn("Caută produse", template_text)
        self.assertIn("Verifică disponibilitatea", template_text)
        self.assertIn("Nu este în stoc", template_text)

    def test_products_template_includes_mcp_apps_host_bridge(self) -> None:
        template_text = _read_products_bundle_text()
        self.assertIn('"ui/initialize"', template_text)
        self.assertIn('"ui/notifications/initialized"', template_text)
        self.assertIn('"ui/notifications/size-changed"', template_text)
        self.assertIn('"ui/open-link"', template_text)
        self.assertIn('"ui/notifications/host-context-changed"', template_text)
        self.assertIn("apteka-products-widget", template_text)

    def test_products_template_includes_theme_script_and_notice(self) -> None:
        html_text = (WIDGET_DIR / "products.html").read_text(encoding="utf-8")
        template_text = _read_products_bundle_text()
        self.assertIn('src="./scripts/products-theme.js"', html_text)
        self.assertIn('id="theme-notice"', template_text)
        self.assertIn(':root[data-theme="dark"]', template_text)

    def test_products_template_limits_theme_polling(self) -> None:
        template_text = _read_products_bundle_text()
        self.assertIn("themeIntervalId", template_text)
        self.assertIn("stableTicks", template_text)
        self.assertIn("clearInterval", template_text)

    def test_products_template_sets_initial_payload_timeout(self) -> None:
        template_text = _read_products_bundle_text()
        self.assertIn("INITIAL_PAYLOAD_WAIT_MS = 10000", template_text)

    def test_products_template_is_responsive(self) -> None:
        template_text = _read_products_bundle_text()
        self.assertIn("scroll-snap-type: x mandatory", template_text)
        self.assertIn("@media (max-width: 520px)", template_text)
        self.assertIn("@media (max-width: 360px)", template_text)


if __name__ == "__main__":
    unittest.main()
