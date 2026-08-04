# Build context is the repository root: `docker build -f apps/worker/Dockerfile .`
# The worker runs the same application package as the API (apps/api/app);
# it is a separate deployable process, not a separate codebase.
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN groupadd --gid 1000 appuser && useradd --uid 1000 --gid appuser --shell /bin/bash --create-home appuser

COPY apps/api/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY apps/api/app ./app
COPY apps/api/alembic.ini ./alembic.ini

RUN mkdir -p /app/data/uploads && chown -R appuser:appuser /app
USER appuser

CMD ["celery", "-A", "app.worker.celery_app", "worker", "--loglevel=INFO", "--concurrency=2"]
