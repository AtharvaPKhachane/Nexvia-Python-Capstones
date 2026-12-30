# Actual verification results — 22 December 2026

## Automated suite
Command: `python -m pytest -q`. **10 passed, 2 warnings in 8.67 seconds** (see pytest-output.txt). The first run found a dedup conflict-count bug; fixed and reran. Warnings concern dependency deprecations (pytest CallSpec2 and FastAPI/Starlette TestClient using httpx); no test failure.

Coverage includes: cycle/unknown dependency validation, successful retry and parallel ordering, backfill, pause/resume during run, event-triggered terminal failure/alert, interval scheduling, allowlist/terms/robots policy, price validation/duplicate/conflict handling, protected API, pagination/filtering/CSV escape and JSON export, scheduled mock crawl and snapshot retrieval.

## Live end-to-end demonstration
Command: `CHROMIUM_PATH=/tmp/chromium python tests/live_demo.py`. Actual server processes used temporary SQLite databases, React production bundles, HTTP requests, Chromium, and the controlled synthetic catalog. Playwright's normal browser download was blocked in the environment; a compatible Chromium 158 binary was obtained through the npm package registry for this smoke test (not bundled). No external target website was crawled.

| Measured item | Observed result |
|---|---|
| PyFlow sample state | success |
| Intentional transient validation failure recovered | 2 attempts |
| Sample DAG execution duration | 2.511 seconds |
| DataHarvest static fixture first run | 3 valid records |
| Static fixture second run | 4 valid records |
| Detected changes | 2 (updated price + new listing) |
| Decoded body bytes, two static runs | 915 |
| JavaScript fixture | success; 4 valid records |
| Dynamic decoded body bytes | 654 |
| Browser JavaScript exceptions observed | 0 |

See live-demo-results.json for raw observed evidence; screenshots in each project; silent sampled screen captures in demos/. Clips are assembled from actual console frames, with dwell time adjusted for visibility rather than a continuous real-time recording. The numbers describe this synthetic fixture only, not a throughput, accuracy or load-performance benchmark.

## Not verified here
Docker Compose cannot be executed because Docker is unavailable. PostgreSQL, Redis pub/sub, Celery worker delivery, third-party websites, configured proxy, public deployment and GitHub publishing were not tested. CLI implementation is included but the smoke test uses REST and UI. Repeat on the evaluation machine and record outcomes honestly. No invented Git history or personal reflection.
