import fs from "node:fs";
import path from "node:path";

import { type Page, expect, test } from "@playwright/test";

declare global {
  interface Window {
    __HOST_REQUESTS__?: Array<{ method: string; params?: unknown }>;
  }
}

const widgetDir = path.resolve(process.cwd(), "app/widgets");

const inlineWidgetAssets = (html: string) =>
  html
    .replace(
      /<link\s+[^>]*?href=(["'])(\.\/[^"']+?\.css)\1[^>]*?>/gi,
      (_match, _quote, relativePath) =>
        `<style>\n${fs.readFileSync(path.join(widgetDir, relativePath), "utf-8")}\n</style>`,
    )
    .replace(
      /<script\s+[^>]*?src=(["'])(\.\/[^"']+?\.js)\1[^>]*?>\s*<\/script>/gi,
      (_match, _quote, relativePath) =>
        `<script>\n${fs.readFileSync(path.join(widgetDir, relativePath), "utf-8")}\n</script>`,
    );

const readWidgetHtml = () =>
  fs.readFileSync(path.join(widgetDir, "products.html"), "utf-8");

const sampleProducts = [
  {
    id: "sku-1",
    name: "Парацетамол 500 мг N10",
    name_ru: "Парацетамол 500 мг N10",
    name_ro: "Paracetamol 500 mg N10",
    manufacturer: "Farmaprim",
    price: 25,
    discount_price: 19.9,
    slug_ru: "paracetamol-tab-500mg-n10",
    slug_ro: "paracetamol-comprimate-500mg-n10",
    image_url: "https://api.apteka.md/media/test/paracetamol.png",
  },
  {
    id: "sku-2",
    name: "Нурофен 200 мг N24",
    name_ru: "Нурофен 200 мг N24",
    name_ro: "Nurofen 200 mg N24",
    manufacturer: "Reckitt",
    price: null,
    slug_ru: "nurofen-200",
    slug_ro: "nurofen-200-ro",
    image_url: "https://api.apteka.md/media/test/nurofen.png",
  },
];

/**
 * Minimal MCP Apps host (like Claude) living in the same window.
 * `onInitialize` is a list of JSON-RPC messages posted right after ui/initialize.
 */
const hostShim = (options: {
  hostContext?: Record<string, unknown>;
  onInitialize?: unknown[];
  products?: unknown[];
}) => `<script>
  (() => {
    const requests = [];
    window.__HOST_REQUESTS__ = requests;
    const products = ${JSON.stringify(options.products ?? sampleProducts)};
    const afterInit = ${JSON.stringify(options.onInitialize ?? [])};
    const hostContext = ${JSON.stringify(options.hostContext ?? { theme: "light" })};
    const makeToolResult = (query) => ({
      content: [{ type: "text", text: "Found products for " + query }],
      structuredContent: {
        query,
        language: "ru",
        api_base_url: "https://api.apteka.md",
        products,
      },
      isError: false,
    });
    window.addEventListener("message", (event) => {
      const payload = event.data;
      if (!payload || typeof payload !== "object" || !payload.method) return;
      requests.push(payload);
      if (payload.method === "ui/initialize") {
        window.postMessage(
          {
            jsonrpc: "2.0",
            id: payload.id,
            result: { protocolVersion: "2026-01-26", capabilities: {}, hostContext },
          },
          "*",
        );
        for (const message of afterInit) window.postMessage(message, "*");
        return;
      }
      if (payload.method === "tools/call") {
        const query = String(payload.params?.arguments?.query || "");
        window.postMessage({ jsonrpc: "2.0", id: payload.id, result: makeToolResult(query) }, "*");
        return;
      }
      if (payload.method === "ui/open-link") {
        window.postMessage({ jsonrpc: "2.0", id: payload.id, result: { isError: false } }, "*");
      }
    });
  })();
</script>`;

const toolResultNotification = {
  jsonrpc: "2.0",
  method: "ui/notifications/tool-result",
  params: {
    content: [{ type: "text", text: "Found 2 products." }],
    structuredContent: {
      query: "парацетамол",
      language: "ru",
      api_base_url: "https://api.apteka.md",
      products: sampleProducts,
    },
    isError: false,
  },
};

const stubNetwork = async (page: Page) => {
  await page.route(/https:\/\/(api|www)\.apteka\.md\/.*/, (route) =>
    route.fulfill({
      contentType: "image/svg+xml",
      body: '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><rect width="8" height="8" fill="#1f55d6"/></svg>',
    }),
  );
};

const openWidget = async (page: Page, shim: string) => {
  await stubNetwork(page);
  await page.setContent(
    inlineWidgetAssets(readWidgetHtml()).replace("<head>", `<head>${shim}`),
    { waitUntil: "domcontentloaded" },
  );
};

const hostMethods = (page: Page) =>
  page.evaluate(() =>
    (window.__HOST_REQUESTS__ || []).map((entry) => entry.method),
  );

test("products widget shell renders without scripts", async ({ page }) => {
  const sanitized = readWidgetHtml().replace(/<script[\s\S]*?<\/script>/g, "");
  await page.setContent(sanitized, { waitUntil: "domcontentloaded" });

  await expect(
    page.locator('[data-widget-shell="search_products"]'),
  ).toBeVisible();
  await expect(page.locator("#products-language-toggle")).toBeVisible();
  await expect(page.locator("#products-theme-toggle")).toBeVisible();
  await expect(page.locator("#products-support-button")).toBeVisible();
  await expect(page.locator("#products-cart-button")).toHaveCount(0);
});

test("hydrates from Claude ui/notifications/tool-result", async ({ page }) => {
  await openWidget(page, hostShim({ onInitialize: [toolResultNotification] }));

  await expect(page.locator(".product-title").first()).toHaveText(
    "Парацетамол 500 мг N10",
  );
  await expect(page.locator(".new-price").first()).toHaveText("19.90 MDL");
  await expect(page.locator(".discount").first()).toHaveText("-20%");
  await expect(page.locator("#products-search-input")).toHaveValue(
    "парацетамол",
  );
  await expect(page.locator(".buy-link").first()).toHaveAttribute(
    "href",
    "https://www.apteka.md/ru/product/paracetamol-tab-500mg-n10",
  );
});

test("out-of-stock product asks about availability via support popup", async ({
  page,
}) => {
  await openWidget(page, hostShim({ onInitialize: [toolResultNotification] }));

  const unavailable = page.locator(".product-card.is-unavailable");
  await expect(unavailable.locator(".new-price")).toHaveText("Нет в наличии");
  await unavailable.getByRole("button", { name: "Уточнить наличие" }).click();

  await expect(page.locator("#products-support-layer")).toBeVisible();
  await expect(page.locator("#products-support-telegram")).toHaveAttribute(
    "href",
    "https://t.me/aptekamd_bot",
  );
  await page.keyboard.press("Escape");
  await expect(page.locator("#products-support-layer")).toBeHidden();
});

test("searches through the MCP host postMessage bridge and opens links via host", async ({
  page,
}) => {
  await openWidget(page, hostShim({}));

  await expect.poll(() => hostMethods(page)).toContain("ui/initialize");
  await page.locator("#products-search-input").fill("нурофен");
  await page.locator("#products-search-input").press("Enter");

  await expect(page.locator(".product-title").first()).toHaveText(
    "Парацетамол 500 мг N10",
  );
  await page.locator(".buy-link").first().click();

  await expect.poll(() => hostMethods(page)).toContain("ui/open-link");
  const methods = await hostMethods(page);
  expect(methods).toContain("ui/notifications/initialized");
  expect(methods).toContain("tools/call");
  expect(methods).toContain("ui/notifications/size-changed");

  const requests = await page.evaluate(() => window.__HOST_REQUESTS__ || []);
  const init = requests.find((entry) => entry.method === "ui/initialize")
    ?.params as {
    appInfo?: { name?: string };
  };
  expect(init?.appInfo?.name).toBe("apteka-products-widget");
  const toolCall = requests.find((entry) => entry.method === "tools/call")
    ?.params as {
    name?: string;
    arguments?: { query?: string; language?: string };
  };
  expect(toolCall?.name).toBe("search_products");
  expect(toolCall?.arguments).toEqual({ query: "нурофен", language: "ru" });
  const openLink = requests.find((entry) => entry.method === "ui/open-link")
    ?.params as {
    url?: string;
  };
  expect(openLink?.url).toBe(
    "https://www.apteka.md/ru/product/paracetamol-tab-500mg-n10",
  );
});

test("falls back to tools/call when tool-result has no structuredContent", async ({
  page,
}) => {
  await openWidget(
    page,
    hostShim({
      onInitialize: [
        {
          jsonrpc: "2.0",
          method: "ui/notifications/tool-input",
          params: { arguments: { query: "аспирин", language: "ru" } },
        },
        {
          jsonrpc: "2.0",
          method: "ui/notifications/tool-result",
          params: {
            content: [{ type: "text", text: "Found 2 products." }],
            isError: false,
          },
        },
      ],
    }),
  );

  await expect(page.locator(".product-title").first()).toHaveText(
    "Парацетамол 500 мг N10",
  );
  await expect(page.locator("#products-search-input")).toHaveValue("аспирин");
});

test("language toggle switches names, links and copy to Romanian without refetch", async ({
  page,
}) => {
  await openWidget(page, hostShim({ onInitialize: [toolResultNotification] }));
  await expect(page.locator(".product-title").first()).toHaveText(
    "Парацетамол 500 мг N10",
  );
  const callsBefore = (await hostMethods(page)).filter(
    (m) => m === "tools/call",
  ).length;

  const toggle = page.locator("#products-language-toggle");
  await expect(toggle).toHaveText("RO");
  await toggle.click();

  await expect(toggle).toHaveText("RU");
  await expect(page.locator(".product-title").first()).toHaveText(
    "Paracetamol 500 mg N10",
  );
  await expect(page.locator(".buy-link").first()).toHaveText("Cumpără");
  await expect(page.locator(".buy-link").first()).toHaveAttribute(
    "href",
    "https://www.apteka.md/ro/product/paracetamol-comprimate-500mg-n10",
  );
  await expect(page.locator("#products-search-input")).toHaveAttribute(
    "placeholder",
    "Caută produse",
  );
  await expect(
    page.locator(".product-card.is-unavailable .new-price"),
  ).toHaveText("Nu este în stoc");
  await expect(page.locator("html")).toHaveAttribute("lang", "ro");
  const callsAfter = (await hostMethods(page)).filter(
    (m) => m === "tools/call",
  ).length;
  expect(callsAfter).toBe(callsBefore);
});

test("follows Claude host theme and lets the user override it", async ({
  page,
}) => {
  await openWidget(
    page,
    hostShim({
      hostContext: { theme: "dark" },
      onInitialize: [toolResultNotification],
    }),
  );

  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");

  await page.evaluate(() =>
    window.postMessage(
      {
        jsonrpc: "2.0",
        method: "ui/notifications/host-context-changed",
        params: { theme: "light" },
      },
      "*",
    ),
  );
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");

  await page.locator("#products-theme-toggle").click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(page.locator("#products-theme-toggle")).toHaveAttribute(
    "aria-label",
    "Светлая тема",
  );
});

for (const width of [320, 768, 1280]) {
  test(`layout has no horizontal page overflow at ${width}px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 800 });
    await openWidget(
      page,
      hostShim({ onInitialize: [toolResultNotification] }),
    );
    await expect(page.locator(".product-card").first()).toBeVisible();

    const overflow = await page.evaluate(
      () =>
        document.documentElement.scrollWidth -
        document.documentElement.clientWidth,
    );
    expect(overflow).toBeLessThanOrEqual(0);
    const toolbar = await page.locator(".search-toolbar").boundingBox();
    expect(toolbar?.width ?? 0).toBeLessThanOrEqual(width);
    await expect(page.locator("#products-search-input")).toBeVisible();
    await expect(page.locator("#products-language-toggle")).toBeVisible();
  });
}
