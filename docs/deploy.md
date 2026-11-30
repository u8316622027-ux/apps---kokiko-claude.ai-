# Деплой Apteka.md для Claude на app.idoctor.md

Сервер — тот же stateless MCP по HTTP (`POST /mcp`, `GET /health`), что и в
apteka-widget-demo. Меняется только контейнер, nginx и домен остаются прежними.

## 1. Сборка образа

GitHub Actions (`.github/workflows/docker-image.yml`) при пуше в `dev`/`main`
публикует образ `<DOCKERHUB_USERNAME>/apps-apteka-claude-ai` с тегами `latest`,
`<ветка>` и `<sha>`. В репозитории нужны секреты `DOCKERHUB_USERNAME` и
`DOCKERHUB_TOKEN` (как в kokiko).

Локально: `docker build -t apps-apteka-claude-ai .`

## 2. Переменные окружения

См. `.env.example`. Для app.idoctor.md:

| Переменная | Значение | Зачем |
| --- | --- | --- |
| `MCP_PUBLIC_URL` | `https://app.idoctor.md/mcp` | из него сервер считает `ui.domain` для Claude |
| `MCP_WIDGET_DOMAIN` | удалить (или пусто) | старое значение `https://app.idoctor.md` от ChatGPT Claude не принимает; сервер его игнорирует |
| `OPENAI_API_KEY`, `SUPABASE_URL`, `SUPABASE_KEY` | как в apteka-widget-demo | FAQ-инструмент и логирование |
| `MCP_REQUEST_LOG_TABLE` | `mcp_request_logs` (по умолчанию) | можно отдельную таблицу, чтобы не смешивать логи |

`APTEKA_BASE_URL` и `APTEKA_MEDIA_BASE_URL` уже зашиты в Dockerfile (`https://api.apteka.md`).

`MCP_PUBLIC_URL` должен **побайтно** совпадать с URL, который вводится в Claude:
`https://app.idoctor.md/mcp` и `https://app.idoctor.md/mcp/` дают разные хеши, и
при несовпадении Claude покажет ошибку `ui.domain` вместо карточек.
Для `https://app.idoctor.md/mcp` домен виджета:
`58fe351810839e9271831b66d731d507.claudemcpcontent.com`.

## 3. Замена контейнера

```bash
docker pull <DOCKERHUB_USERNAME>/apps-apteka-claude-ai:latest
docker stop <старый-контейнер> && docker rm <старый-контейнер>
docker run -d --name apteka-claude --restart unless-stopped \
  -p 127.0.0.1:8000:8000 --env-file /path/to/apteka-claude.env \
  <DOCKERHUB_USERNAME>/apps-apteka-claude-ai:latest
```

Порт и имя подставьте те, на которые сейчас смотрит nginx.

## 4. Проверка

```bash
curl -s https://app.idoctor.md/health
# {"status":"ok"}

curl -s -X POST https://app.idoctor.md/mcp -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
# должно быть ровно 2 инструмента: search_products, support_knowledge_search

curl -s -X POST https://app.idoctor.md/mcp -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":2,"method":"resources/read","params":{"uri":"ui://widget/products.html"}}' \
  | grep -o '"domain":"[^"]*"'
# "domain":"58fe351810839e9271831b66d731d507.claudemcpcontent.com"
```

Затем в Claude: **Customize > Connectors > Add custom connector**, URL
`https://app.idoctor.md/mcp`, без авторизации (см. README).

## 5. Что учесть

- OpenAI-версия на этом домене перестанет работать (корзины и checkout в новом
  сервере нет). Заявка в OpenAI отклонена, так что это ожидаемо.
- В базе FAQ (Supabase, `match_faq_chunks`) есть фрагмент «Твои возможности» —
  описание корзины/checkout/трекинга для старого бота. Claude может прочитать его
  и пообещать то, чего в демо нет. Лучше удалить или переписать этот фрагмент.
- После смены инструментов на сервере в Claude может понадобиться отключить и
  снова включить коннектор, чтобы он перечитал `tools/list`.
