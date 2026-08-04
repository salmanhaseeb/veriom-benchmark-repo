.PHONY: up down build logs \
        api-install api-lint api-format api-typecheck api-test api-migrate api-seed \
        web-install web-lint web-typecheck web-test web-e2e web-build \
        test lint

# --- Docker Compose (full stack) ---

up:
	docker compose up --build

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f

# --- Backend (apps/api) ---

api-install:
	cd apps/api && pip install -r requirements-dev.txt

api-lint:
	cd apps/api && ruff check . && ruff format --check .

api-typecheck:
	cd apps/api && mypy app

api-test:
	cd apps/api && pytest

api-migrate:
	cd apps/api && alembic upgrade head

api-seed:
	cd apps/api && python -m scripts.seed

# --- Frontend (apps/web) ---

web-install:
	npm install

web-lint:
	npm run lint --workspace apps/web

web-typecheck:
	npm run typecheck --workspace apps/web

web-test:
	npm run test --workspace apps/web

web-e2e:
	npm run test:e2e --workspace apps/web

web-build:
	npm run build --workspace apps/web

# --- Aggregate ---

lint: api-lint web-lint

test: api-test web-test
