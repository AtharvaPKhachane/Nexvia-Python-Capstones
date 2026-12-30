# B4-PY-01 — PyFlow Orchestrator

Lightweight single-controller workflow orchestration platform: trusted Python DAG configurations, dependency-aware asyncio workers, interval/event/manual scheduling, backfills, operational alerts and a React monitoring console.

## Run
From repository root follow the root README: `python launch.py pyflow` (port 8001) or `docker compose up --build`. Interactive REST API: http://localhost:8001/docs.

## Architecture & data
```mermaid
flowchart LR
  UI[React operations console] --> API[FastAPI controller]
  CLI[Python CLI] --> API
  API --> DAG[DAG validator / topological layers]
  DAG --> Scheduler[Asyncio scheduler and event dispatcher]
  Scheduler --> Workers[Bounded async task workers]
  Workers --> DB[(PostgreSQL / SQLite)]
  API --> DB
  Workers -. update notices .-> Redis[(Redis optional)]
  Workers --> Alerts[Failure alert records]
  Alerts --> DB
```
See docs/API.md. Workflow and run payloads are versioned by run's task state; changing a workflow definition does not modify a running DAG. Persistence uses a SQL document table.

## DAG semantics
A workflow contains task IDs, action names, upstream IDs, retry budgets, exponential backoff base and optional event / interval trigger. Kahn-style topological layers reject cycles, missing parents and duplicate IDs. An asyncio event for each parent releases successors as soon as all parents succeed. Tasks without dependency links may overlap; global concurrency is bounded to eight active tasks. Exhausted retry creates an actionable console alert, and downstream tasks are skipped. Pausing prevents new runs and future task starts/retries; already-running work is not killed. Backfill creates one run per inclusive date (max 91/request), capped by a 120-run queue; logical dates flow into task context. Interval scheduler uses UTC and a one-second tick. It does not replay missed intervals after downtime: use backfill to recover.

## Sample DAG
```mermaid
flowchart LR
  E[extract] --> T[clean / transform]
  E --> V[validate / transient fail then retry]
  T --> P[publish]
  V --> P
```

Edit workflows/sample.py to define a trusted Python DAG, or register workflows/custom.json via REST CLI. The shipped task actions transform synthetic data; Python task implementations are trusted local code in engine.py, not executable remote user inputs. An operator can add new local actions by extending the models/action dispatcher. Logs and Gantt bars are polled from persisted records every 1.2 seconds. Timing includes retry waits. Failure alerts are durable in-app records, not email/SMS notifications.

## CLI (from repo root)
PowerShell:
```powershell
$env:PYTHONPATH=".;B4-PY-01"
python -m pyflow.cli list
python -m pyflow.cli define B4-PY-01/workflows/custom.json
python -m pyflow.cli trigger daily-etl
python -m pyflow.cli status <run-id>
python -m pyflow.cli pause daily-etl
python -m pyflow.cli resume daily-etl
python -m pyflow.cli backfill daily-etl 2026-12-01 2026-12-03
```
Bash use `export PYTHONPATH=.:B4-PY-01`. Set API_KEY to match the server.

## Limits
Single API process is required; no leader election, distributed worker recovery, transactional task outputs, or exactly-once guarantees. Restart marks unfinished runs interrupted. SQLite development/test path verified; Docker PostgreSQL and Redis integration require local verification. Queue capacity and interval granularity are deliberate prototype limits.
