# Veriom Benchmark SaaS



A small, production-style multi-tenant SaaS application used as a **controlled
benchmark** for architecture, security, code-quality, and software-audit
tooling.

This repository's initial version is a clean, reasonably secure baseline —
see [`benchmark/README.md`](benchmark/README.md) for how it will later be used
to host isolated, documented defects for benchmarking purposes.

## What's in here

A document-management SaaS: users register, create organizations, invite
teammates with roles, create projects, upload documents (processed
asynchronously by a worker), manage API keys and webhooks, and see an
organization-scoped audit log. See [`docs/architecture.md`](docs/architecture.md)
for the full design.

| Area        | Stack                                                        |
| ----------- | ------------------------------------------------------------- |
| Frontend    | Next.js (App Router) + TypeScript + Tailwind CSS + Vitest + Playwright |
| Backend     | FastAPI + SQLAlchemy + Alembic + Pydantic + Pytest             |
| Worker      | Celery + Redis                                                 |
| Database    | PostgreSQL                                                      |
| Infra       | Docker Compose + GitHub Actions                                 |

```
apps/web       Next.js frontend
apps/api       FastAPI backend
apps/worker    Celery worker (shares the api's application code)
packages/shared TypeScript types shared with the frontend
infra          Deployment-related configuration
docs           Architecture, API, and security documentation
tests          Cross-cutting/integration test placeholders
benchmark      Benchmark case infrastructure
```

## Quick start (Docker Compose)

Requires Docker and Docker Compose.

```bash
cp .env.example .env
# Edit .env and set a real SECRET_KEY, e.g.:
#   python3 -c "import secrets; print(secrets.token_urlsafe(48))"

docker compose up --build
```

This starts PostgreSQL, Redis, the API (migrations run automatically on
startup), the Celery worker, and the web frontend:

- Frontend: http://localhost:3000
- API: http://localhost:8000 (docs at http://localhost:8000/docs)

To seed a demo organization/user once the API container is up:

```bash
docker compose exec api python -m scripts.seed
```

This creates `demo@veriom.test` / `demo-password-123` (owner of a demo
organization) and `admin@veriom.test` / `admin-password-123` (system admin).

## Local development (without Docker)

### Backend (`apps/api`)

```bash
cd apps/api
python -m venv .venv && source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -r requirements-dev.txt
cp .env.example .env   # if present, or create one — see below
alembic upgrade head
uvicorn app.main:app --reload
```

Required environment variables (see `docs/security.md`): `SECRET_KEY`,
`DATABASE_URL` (e.g. `sqlite:///./local_dev.db` for quick local use, or a
`postgresql+psycopg://...` URL), `REDIS_URL`, `CORS_ORIGINS`.

Run the Celery worker separately:

```bash
cd apps/api
celery -A app.worker.celery_app worker --loglevel=INFO
```

### Frontend (`apps/web`)

```bash
npm install               # from the repo root (npm workspaces)
cp apps/web/.env.example apps/web/.env.local
npm run dev --workspace apps/web
```

## Running tests

```bash
# Backend: lint, type-check, tests
cd apps/api
ruff check . && ruff format --check .
mypy app
pytest

# Frontend: lint, type-check, unit tests, e2e
npm run lint --workspace apps/web
npm run typecheck --workspace apps/web
npm run test --workspace apps/web
npx playwright install --with-deps chromium   # first time only
npm run test:e2e --workspace apps/web
```

Or via the Makefile: `make lint`, `make test`, `make web-e2e`, etc. — see
[`Makefile`](Makefile) for the full list of targets.

## Documentation

- [`docs/architecture.md`](docs/architecture.md) — layered architecture,
  multi-tenancy model, background processing
- [`docs/api.md`](docs/api.md) — endpoint reference
- [`docs/security.md`](docs/security.md) — security baseline and known v1
  simplifications
- [`benchmark/README.md`](benchmark/README.md) — how this repo is used as a
  benchmark
