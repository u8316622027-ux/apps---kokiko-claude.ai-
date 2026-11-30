# Apteka.md for Claude

Search the Apteka.md pharmacy catalog in Moldova from Claude. Browse matching
medicines, vitamins, cosmetics and medical devices in interactive cards with
names, manufacturers, prices in MDL, images and links when those details are
available in the catalog. Open a product page on [apteka.md](https://www.apteka.md/)
to continue shopping and complete a purchase on the pharmacy website.

Claude can also answer common customer questions (delivery, payment, pharmacy
working hours, ordering) from the Apteka.md support knowledge base.

## Connect to Claude

1. Open Claude's **Customize > Connectors** section.
2. Select **Add > Add custom connector**.
3. Enter **Apteka.md** as the name and this remote MCP server URL:

   ```text
   https://app.idoctor.md/mcp
   ```

4. Choose **No sign in** and leave request headers empty. Searching the public
   catalog does not require an Apteka.md account or an API key.
5. Select **Add**, then enable Apteka.md for your conversation.

Access to custom connectors also depends on your Claude account and workspace
settings. See Claude's [custom connector guide](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp).

## Try these requests

- "Find paracetamol at Apteka.md."
- "Найди парацетамол в Apteka.md."
- "Găsește paracetamol în Apteka.md."
- "Как работает доставка в Apteka.md?"

Use product names, active ingredients or keywords. Product cards can be shown in
Russian or Romanian (the **RO/RU** button switches the language) and in a light
or dark theme. Check the product page for the latest price and availability.
For products that are not in stock, the card offers to check availability via
Viber, Telegram, Facebook or phone. If a search finds nothing, try a shorter
query or another product name.

The catalog data is informational. It is not medical advice; consult a doctor
or pharmacist before using medicines.

## MCP tool reference

The connector exposes two read-only tools.

### `search_products`

| Argument | Required | Meaning |
| --- | --- | --- |
| `query` | Yes | Product name, active ingredient or free-text search query. |
| `limit` | No | Maximum number of returned products, as an integer of at least 1. |
| `language` | No | Preferred result language: `ru` or `ro`. |

Example request for an MCP client:

```json
{
  "jsonrpc": "2.0",
  "id": "apteka-search-ru",
  "method": "tools/call",
  "params": {
    "name": "search_products",
    "arguments": {
      "query": "парацетамол",
      "limit": 5,
      "language": "ru"
    }
  }
}
```

Example with a Romanian query and preferred language:

```json
{
  "jsonrpc": "2.0",
  "id": "apteka-search-ro",
  "method": "tools/call",
  "params": {
    "name": "search_products",
    "arguments": {
      "query": "paracetamol",
      "limit": 5,
      "language": "ro"
    }
  }
}
```

The response includes `structuredContent.products` and `structuredContent.no_results`.
The interactive product cards are served from `ui://widget/products.html` using
the MCP Apps UI extension.

### `support_knowledge_search`

| Argument | Required | Meaning |
| --- | --- | --- |
| `query` | Yes | Customer support question. |
| `limit` | No | Maximum number of returned knowledge entries, as an integer of at least 1. |

The response includes `structuredContent.chunks` with the matching support
entries. This tool has no widget; Claude answers in text.

## Support and privacy

- Phone: [022 802 000](tel:+37322802000).
- Telegram: [@aptekamd_bot](https://t.me/aptekamd_bot).
- Terms of use: [user agreement](https://www.apteka.md/ru/polizovateliskoe-soglashenie).
- Privacy policy: [personal data policy](https://www.apteka.md/ru/politika-obrabotki-dannyh).

Use the search field for product queries; it does not require contact or payment
details. Search queries may be logged to improve the service.
