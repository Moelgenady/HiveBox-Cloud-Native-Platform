# HiveBox Cloud Native Platform

A fresh, containerized three-tier application for monitoring configured openSenseMap boxes.

## Architecture

- React + Vite frontend, served by one NGINX container.
- Flask REST API.
- PostgreSQL for application persistence.
- Valkey for the latest sensor-data cache.
- MinIO for immutable JSON snapshots.
- APScheduler for 5-minute cache refresh and storage jobs.
- Prometheus instrumentation at `/metrics`.

Browser traffic:
- `/` -> React static build
- `/api/*` -> Flask API

## Requirements

- Docker Engine
- Docker Compose plugin
- Git

## 1. Configure

```bash
cp .env.example .env
```

Edit `.env`. Set `SENSEBOX_IDS` to comma-separated openSenseMap box IDs.
The example IDs are placeholders and should be replaced with real IDs.

## 2. Start

```bash
docker compose up --build -d
docker compose ps
docker compose logs -f backend
```

The first MinIO startup creates the configured bucket using the `minio-init` service.

## 3. URLs

- Frontend: http://localhost
- Temperature API: http://localhost/temperature
- Prometheus metrics: http://localhost/metrics
- Readiness: http://localhost/readyz
- Manual cache refresh: `POST http://localhost/cache`
- Manual snapshot: `POST http://localhost/store`

NGINX exposes the exact required root paths and also supports optional `/api/*` aliases.

## 4. Useful commands

```bash
docker compose logs -f
docker compose logs -f backend
docker compose exec backend flask --help
docker compose down
```

Keep the PostgreSQL and MinIO named volumes when stopping the stack. To delete all local data:

```bash
docker compose down -v
```

## API behavior

- `GET /api/temperature`: serves cached data; refreshes synchronously if the cache is absent or older than 5 minutes.
- `POST /api/cache`: fetches current configured boxes and replaces the Valkey cache.
- `POST /api/store`: writes a new timestamped JSON object to MinIO.
- `GET /api/readyz`: HTTP 200 only if more than half of configured boxes are accessible and the latest successful cache refresh and storage write are each no older than 10 minutes.
- `GET /api/metrics`: default Flask/process metrics plus HiveBox custom metrics.

The cache refresh interval is 5 minutes; cache entries are retained for 15 minutes so readiness can detect data older than two cycles. The scheduled jobs run every 5 minutes. For this Phase 1 Compose setup, run one backend replica because the scheduler is in-process. Phase 2/3 will separate/engineer this runtime more rigorously.

## Temperature classification

The specified requirements leave exactly 10°C and 37°C undefined. This implementation uses:
- `< 10`: `Too Cold`
- `10 <= average <= 37`: `Good`
- `> 37`: `Too Hot`

## Git workflow

Create a phase branch, commit work in logical units, push it, then merge through a PR:

```bash
git switch -c phase-1/application-development
git add .
git commit -m "feat: scaffold HiveBox application"
git remote add origin <REMOTE_REPOSITORY_URL>
git push -u origin phase-1/application-development
```

If `origin` already exists, inspect it with `git remote -v`; update it with `git remote set-url origin <REMOTE_REPOSITORY_URL>` rather than adding a second `origin`.

After review and tests, open a PR from `phase-1/application-development` into `main`.
