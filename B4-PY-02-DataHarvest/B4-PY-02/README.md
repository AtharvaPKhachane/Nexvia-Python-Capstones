# B4-PY-02 — DataHarvest

Configurable, permission-based web extraction platform. Static HTML uses HTTPX + BeautifulSoup; dynamic JavaScript uses Playwright and one reused browser with isolated sequential page contexts. Celery + Redis dispatches Docker-mode crawls. Local mode uses an asyncio queue. Pydantic validates each record; prices, content and structural changes are tracked across successful snapshots.

## Architecture
```mermaid
flowchart LR
  UI[React admin console] --> API[FastAPI / API-key auth]
  API --> S[UTC interval scheduler]
  S --> Q[Celery Redis or local async queue]
  Q --> C[Bounded crawler]
  C --> R[Allowlist, robots, throttle]
  R --> W[Approved pages]
  C --> P[BeautifulSoup / Playwright]
  P --> V[Pydantic validation and enrichment]
  V --> D[Deduplication / snapshot comparison]
  D --> DB[(PostgreSQL / SQLite)]
  API --> DB
  API --> E[Filtered REST / CSV / JSON]
```

## Start and demo
Use root README; port 8002. The controlled internal fixture provides static/dynamic product catalogs and robots.txt; advance the catalog to generate an observed update. Default fixture URL uses localhost or dataharvest service in Compose. Source definition fields are documented in docs/API.md; edit via console configuration or submit JSON. Sample crawlers/static.json. For actual permitted external origins set CRAWL_ALLOWED_ORIGINS as comma-separated exact scheme+host+port origins (no trailing slash), review site terms, set terms_confirmed true, and use approved selectors. The provided Common Crawl archive is mission context only; the demo does not download external datasets.

## Extraction and data quality
- Static mode fetches bounded response bodies. Dynamic mode reuses one browser with at most one active page context per worker; request routing denies cross-origin/non-GET requests and follows the same robots and throttle checks. Same-origin resources limited to document/script/JSON requests; sites needing additional resources may be unsupported.
- Normalize whitespace/title case; require a nonempty key/title, valid nonnegative finite price; reject prices above configured maximum. Stable listing IDs preferred, hash of page URL and title fallback.
- Deduplication is per source across URLs; repeated key retains first record, conflicts are counted.
- Compare successful snapshots: new, changed title/price/currency/URL, removed listings, >50% price-change anomaly; structural signature detects tag/class changes. Invalid observations suppress removal alerts for that run. No valid records or missing item selector fails without overwriting last good snapshot. Repair source selectors in console when a layout changes.
- Latest rows served with pagination, source/title/min/max price filters and downloadable CSV/JSON. CSV guards common spreadsheet-formula injection prefixes. Historical successful snapshots are addressable by run ID.
- Run monitor includes state, duration, success rate, data-body bytes received (not actual wire bandwidth), rejection/duplicate counts and optional proxy request outcome. No proxy rotation or anti-ban evasion. Set CRAWL_PROXY only to an approved proxy URL; omit credentials from logs and source control.

## Responsible crawling
The origin allowlist is an explicitly operator-managed control, not consent by itself. Respect site terms and robots; no CAPTCHA bypass, login bypass, paywall circumvention, proxy rotation, or personal data extraction. Public-IP check is defense in depth, not a hardened SSRF boundary; for production add outbound firewall, pinned DNS and policy-enforced egress. Redirects disabled; robots errors deny crawling except 404 (no robots file). Crawl-delay / request-rate honored and minimum 1s between requests. Max 10 pages/source, 2MB per response, 1000 selected records/page. Demo fixture permits only /fixture/ paths and excludes /fixture/private in robots.txt. Celery default concurrency one, local queue one, so no cross-source request bursts. Do not expose publicly with development key.

## Limits
Single scheduler, single crawler worker, no distributed throttling, crash-recovery reconciliation or automatic generalized selector repair. No automatic retry of browser/HTTP failures (schedule/manual retry instead); no bypass of rate limit errors. No full proxy monitoring cluster; proxy outcome is derived from each run. Storage is document-based MVP; no retention policy. PostgreSQL/Celery Docker topology authored, not executed in this environment.

For a custom local fixture source in Docker Compose, use `http://dataharvest:8002/fixture/static` (not localhost inside the worker container). For local development use `http://localhost:8002/fixture/static`.
