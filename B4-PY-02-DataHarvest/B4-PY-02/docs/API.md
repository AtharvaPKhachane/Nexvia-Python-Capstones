# DataHarvest REST API
Base http://localhost:8002; Swagger /docs and /openapi.json. All /api endpoints need X-API-Key. 401 missing/invalid key, 404 unknown object, 409 busy source/queue, 422 validation/allowlist error.

| Method | Path | Purpose |
|---|---|---|
| GET | /api/sources | Current configurations |
| POST | /api/sources | Register or replace source |
| POST | /api/sources/{id}/trigger | Queue run |
| GET | /api/runs | Latest 200 runs |
| GET | /api/runs/{id} | Run outcome, changes, quality, bytes |
| GET | /api/snapshots/{run-id} | Historical successful snapshot |
| GET | /api/datasets | Latest rows, offset (default 0), limit (default 50, max 500) |
| GET | /api/export/csv | Filtered CSV |
| GET | /api/export/json | Filtered JSON |
| POST | /api/fixture/advance | Toggle synthetic demo version |

Dataset/export query params: source, q (title substring), min_price, max_price. Record fields: source_id, key, title, normalized_title, price, currency, url. Source fields: id, name, urls (1–10), mode (static/dynamic), item_selector, title_selector, price_selector, id_attribute (data-id), currency (USD), delay_seconds (1–60), interval_seconds (0 manual), max_price, terms_confirmed (required true).
