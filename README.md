# Infra Monitoring Dashboard

[![CI](https://github.com/donny-devops/infra-monitoring-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/donny-devops/infra-monitoring-dashboard/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> Self-hosted infrastructure monitoring: hosts push metrics to a Flask API, a scheduler evaluates alert rules, Claude generates insights, and a React dashboard streams it all live.

## Architecture

```mermaid
flowchart LR
    Agents[Hosts / agents] -->|POST /api/v1/ingest<br/>Bearer ingest token| API[Flask API<br/>gunicorn :5000]
    UI[React + Vite UI<br/>nginx :8080] -->|/api proxy, SSE| API
    API --> PG[(PostgreSQL 16)]
    API --> Redis[(Redis 7)]
    Worker[APScheduler worker] --> PG
    Worker -->|alert evaluation,<br/>pruning, AI analysis| Claude[Anthropic API]
```

| Service | Source | Port (host) |
| --- | --- | --- |
| `frontend` | `frontend/` (React 19, Vite, Tailwind; nginx-unprivileged) | `${FRONTEND_PORT:-5173}` |
| `backend` | `backend/` (Flask 3, SQLAlchemy, gunicorn) | `127.0.0.1:5000` |
| `worker` | `backend/app/workers/scheduler.py` | none |
| `postgres` / `redis` | official images | `127.0.0.1:5432` / `127.0.0.1:6379` |

## Quickstart

```bash
git clone https://github.com/donny-devops/infra-monitoring-dashboard.git
cd infra-monitoring-dashboard
cp .env.example .env    # set SECRET_KEY, POSTGRES_PASSWORD and (optionally) ANTHROPIC_API_KEY
docker compose up -d --build
docker compose ps       # backend and frontend should report "healthy"
```

Open http://localhost:5173. On start, the backend runs `python -m app.init_db`.
It applies Alembic migrations if `backend/migrations/` exists, and otherwise
creates any missing tables.

Register a host and push a sample:

```bash
curl -s -X POST localhost:5000/api/v1/hosts -H 'Content-Type: application/json' \
  -d '{"name":"web-1","hostname":"web-1.internal","environment":"production"}'
# copy "ingest_token" from the response, then:
curl -s -X POST localhost:5000/api/v1/ingest -H 'Authorization: Bearer <ingest_token>' \
  -H 'Content-Type: application/json' -d '{"cpu_pct": 42.5, "mem_pct": 61.0, "disk_pct": 70.2}'
```

Accepted metric fields are `cpu_pct`, `mem_pct`, `mem_used_mb`, `disk_pct`,
`disk_used_gb`, `net_rx_kbps`, `net_tx_kbps`, `load_1m`, `load_5m` and `load_15m`.

## API overview

All routes are under `/api/v1` unless noted:

- `GET /health`, `GET /ready`, `GET /stats`
- `GET|POST /hosts`, `GET|PATCH|DELETE /hosts/<id>`
- `POST /ingest` (requires the host's bearer ingest token)
- `GET /hosts/<id>/metrics`, `/hosts/<id>/metrics/latest`, `/hosts/<id>/metrics/stream` (SSE), `/metrics/stream` (SSE)
- `GET /alerts`, `POST /alerts/<id>/acknowledge|resolve|analyze`, and `GET|POST|PATCH|DELETE /alert-rules`
- `GET /insights`, `POST /insights/analyze`, `POST /insights/weekly-summary`, `GET /insights/stream` (SSE)
- `GET|POST /maintenance`, `GET|PATCH|DELETE /maintenance/<id>`, `POST /maintenance/suggest`
- `/api/security/*`: PagerDuty payloads, Wazuh rules, Nmap import, threat-intel enrichment

> **Security note:** only `/ingest` is authenticated. Every other route,
> including host registration, which returns ingest tokens, is open to anyone
> who can reach the backend or the frontend's `/api` proxy. Keep the stack on a
> trusted network or put an authenticating reverse proxy in front of it.

## Configuration

Set these in `.env` (see `.env.example`):

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Flask secret. With `FLASK_ENV=production`, startup fails if it is unset or `dev-secret`. |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | Database credentials used by compose. |
| `ANTHROPIC_API_KEY`, `AI_ANALYSIS_ENABLED` | Claude-powered insights. |
| `METRIC_RETENTION_DAYS`, `SCHEDULER_TIMEZONE`, `LOG_LEVEL` | Worker and retention settings. |
| `CORS_ORIGINS` | Comma-separated origins allowed to call `/api/*` cross-origin. Empty by default; `*` is rejected. |

## Development

```bash
# backend
cd backend && python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests

# frontend (Vite proxies /api to localhost:5000)
cd frontend && npm ci && npm run dev
npm run build    # tsc --noEmit && vite build
```

CI (`.github/workflows/ci.yml`) builds the frontend, installs and tests the
backend, and builds both images. It checks that they run as non-root and that
the frontend becomes healthy.

## License

MIT. See [LICENSE](LICENSE).
