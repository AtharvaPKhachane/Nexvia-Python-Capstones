# PyFlow Orchestrator — 10-minute presentation script
Presenter: Atharva Padmakar Khachane (review and personalize before delivery).

1. **Problem** (1:00) — Cron scripts without dependencies often hide failures. Need a durable run history, scheduling, retries and operational visibility.
2. **Scope** (0:45) — Single-controller orchestration with trusted Python DAGs, a REST API and CLI; distinguish from a production distributed scheduler.
3. **Architecture** (1:15) — Show diagram in B4-PY-01/README: React/CLI -> FastAPI -> asyncio engine -> PostgreSQL/SQLite; Redis optional update notices. Explain database source of truth.
4. **Dependency resolution** (1:15) — Explain indegree/topological layers and cycle detection; demonstrate extract -> clean + validate -> publish. Parent events permit overlapping branches.
5. **Reliability** (1:00) — Retry count + exponential backoff; permanent failure creates alert, descendants skipped; explain pausing semantics.
6. **Live demo** (2:15) — Open console, trigger Retail ETL, watch logs and Gantt, show successful retry, queue two dates or use API/CLI.
7. **Results** (1:00) — Read actual docs/TEST-RESULTS.md and docs/live-demo-results.json. Report measured sample timing as a local observation, not benchmark.
8. **Challenges and next steps** (1:00) — Explain single-process recovery, one-second scheduling, backfill limits; future distributed queues/leader election/metrics and notifications.
9. **Close** (0:30) — Summarize demonstrated functionality and disclose which portions you personally reviewed, tested or modified.

Total: 10:00. Use screenshots or recorded demo if live network is unreliable.
