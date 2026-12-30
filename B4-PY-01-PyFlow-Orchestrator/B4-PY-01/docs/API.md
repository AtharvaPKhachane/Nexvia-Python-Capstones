# PyFlow REST API
Base http://localhost:8001; Swagger /docs; schema /openapi.json. All /api endpoints require X-API-Key. /health and frontend assets are public. Errors: 401 invalid key, 404 unknown entity, 409 paused/queue full, 422 invalid request.

| Method | Path | Request / result |
|---|---|---|
| GET | /api/workflows | List definitions, pause and scheduling state |
| POST | /api/workflows | Workflow JSON; 201 |
| GET | /api/workflows/{id}/graph | Topological layers and tasks |
| POST | /api/workflows/{id}/trigger | 202 run |
| POST | /api/workflows/{id}/pause | Paused definition |
| POST | /api/workflows/{id}/resume | Resumed definition |
| POST | /api/workflows/{id}/backfill | {"start":"2026-12-01","end":"2026-12-03"}; runs |
| POST | /api/events/{event} | Matching unpaused workflow runs |
| GET | /api/runs | Latest 200 runs |
| GET | /api/runs/{id} | Task states, outputs, timestamps, attempts and logs |
| GET | /api/alerts | Failure alert records |

Workflow fields: id/name/tasks, interval_seconds (0 manual), event optional. Task fields: id/action/upstream/retries/backoff/seconds. Run states queued/running/success/failed/interrupted; tasks additionally retry_wait/skipped. Logical dates UTC unless backfill day string.
