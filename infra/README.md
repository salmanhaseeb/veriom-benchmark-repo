# Infra

Deployment-related configuration for this repository, and where to find it:

- **Local/dev orchestration**: [`docker-compose.yml`](../docker-compose.yml)
  at the repo root brings up Postgres, Redis, the API, the worker, and the
  web frontend together (`docker compose up --build`).
- **Container images**: each app owns its own `Dockerfile`
  (`apps/api/Dockerfile`, `apps/worker/Dockerfile`, `apps/web/Dockerfile`),
  built with the repo root as build context so the worker image can reuse
  the API's application code.
- **CI**: GitHub Actions workflows live under `.github/workflows/` (a
  location GitHub requires), not here — see `backend.yml`, `frontend.yml`,
  and `docker.yml`.
- **Database migrations**: managed by Alembic in `apps/api/alembic/`, run
  automatically on API container startup via `apps/api/docker-entrypoint.sh`.

This directory is reserved for infrastructure concerns that don't have a more
specific home — for example, future reverse-proxy configuration, IaC
(Terraform/Pulumi) for a real cloud deployment, or environment-specific
Compose overrides. None of that exists yet in this v1 baseline.
