# Milestone implementation and verification matrix
Scope: reproducible capstone MVP, not production certification.

| Milestone | Implementation | Verification / scope |
|---|---|---|
| PY-01 1 — Python DAG definition | workflows/sample.py, JSON models, API and CLI | Built-in trusted Python actions; no arbitrary remote code |
| PY-01 2 — Topological execution | models.topo, async parent events, semaphore | Tests verify cyclic/missing dependencies rejected, sibling overlap and downstream ordering |
| PY-01 3 — Retry, alerts, pause/resume | engine task loop, backoff, durable alerts, gate | Unit tests demonstrate retry, terminal failure, pause of pending downstream task and resume; notification is in-app only |
| PY-01 4 — Historical backfills | inclusive date range, immutable logical date | Two-date API test; max 91 days per request |
| PY-01 5 — Console | compiled React frontend, run history, logs, Gantt, duration | Chromium demo and screenshots; polling not push streaming |
| PY-01 6 — REST and CLI | FastAPI OpenAPI + urllib CLI | REST exercised via test and browser; CLI source provided, run locally |
| PY-02 1 — Configurable scheduled crawling | Source, async scheduler, BeautifulSoup | Real local static crawl; scheduler tested with controlled mocked collection |
| PY-02 2 — Dynamic pages and throttling | Playwright, browser reused per crawl, isolated serial contexts, robots policy | Real Chromium fixture; only approved same-origin GET resources; bounded one-page pool |
| PY-02 3 — Detect successive changes | comparison, stable IDs, structural signature | Local repeat crawl shows price update and new listing; structural signature can also change due to listing count |
| PY-02 4 — Quality/enrichment | Pydantic, normalized title, duplicates, >50% anomaly rule | Unit tests invalid negative price and dedup, observed price anomaly; heuristic not ML |
| PY-02 5 — Secured delivery | API-key, filters, pagination, CSV/JSON, historical snapshot API | Automated security, filters, pagination and export tests |
| PY-02 6 — Admin monitoring | React history, success rate, byte counts, quality and proxy outcome | Browser screenshots; no configured proxy tested, byte count is decoded response bodies not network bandwidth |

Both dashboards use local SQLite for tested runs. Docker Compose/PostgreSQL/Redis/Celery are configured but require verification on a Docker-capable computer. Production readiness would require multiple workers with safe coordination, durable scheduling/recovery, migrations, hardened egress and multi-user authentication.
