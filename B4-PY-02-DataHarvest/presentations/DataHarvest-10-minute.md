# DataHarvest — 10-minute presentation script
Presenter: Atharva Padmakar Khachane (review and personalize before delivery).

1. **Problem** (1:00) — Web layouts change, duplicates and invalid prices silently corrupt analytics. Responsible collection needs rules, quality checks and history.
2. **Architecture** (1:15) — Show diagram in B4-PY-02/README: FastAPI scheduler -> Celery/Redis or local queue -> HTTPX/BeautifulSoup/Playwright -> validation -> database -> API/export.
3. **Crawler configuration and compliance** (1:15) — Explain CSS selectors, exact-origin allowlist, robots caching, throttle, bounded payloads; site permission is mandatory. No anti-ban evasion.
4. **Dynamic rendering** (1:00) — Explain isolated sequential Playwright contexts, request routing, inline JS demo page and bounded pool.
5. **Quality and change detection** (1:15) — Pydantic price and title rules; stable IDs, dedup, title normalization; compare old/new snapshots, flag >50% price changes, and detect tag/class signature changes.
6. **Live demo** (2:00) — Trigger static fixture, advance version and trigger again. Inspect changed price and new listing. Trigger dynamic source; open Datasets, filter and export.
7. **Results** (0:45) — Use real numbers in docs/live-demo-results.json and docs/TEST-RESULTS.md, not invented performance claims.
8. **Challenges and next steps** (1:00) — Discuss selector repair, proxy health limitations, egress hardening, distributed rate limiting and retention.
9. **Close** (0:30) — Summarize findings and clearly identify your own reviewed, tested or modified work.

Total: 10:00. Keep the fixture local for a deterministic, permission-safe demonstration.
