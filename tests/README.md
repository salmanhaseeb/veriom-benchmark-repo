# Cross-cutting / integration tests

Unit and integration tests that exercise a single app in isolation live next
to that app (`apps/api/tests`, `apps/web/src/tests`, `apps/web/e2e`).

This directory holds tests that exercise the **whole running stack** (all of
API + worker + Postgres + Redis + web, as started by
`docker compose up --build`), as opposed to a single service in isolation.

These are opt-in (they require the stack to already be running) and are not
part of the per-app CI jobs, which test each app independently without needing
Docker. Run them locally against a running `docker compose up --build` stack:

```bash
pip install -r tests/integration/requirements.txt
API_BASE_URL=http://localhost:8000/api/v1 pytest tests/integration
```
