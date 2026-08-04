from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import DbSession
from app.core.config import get_settings

router = APIRouter(tags=["health"])
settings = get_settings()


class ComponentStatus(BaseModel):
    status: str
    detail: str | None = None


class HealthResponse(BaseModel):
    status: str
    database: ComponentStatus
    redis: ComponentStatus
    worker: ComponentStatus


@router.get("/health", response_model=HealthResponse)
def health(db: DbSession) -> HealthResponse:
    database_status = _check_database(db)
    redis_status = _check_redis()
    worker_status = _check_worker()

    overall = "ok" if database_status.status == "ok" and redis_status.status == "ok" else "degraded"
    return HealthResponse(status=overall, database=database_status, redis=redis_status, worker=worker_status)


def _check_database(db: Session) -> ComponentStatus:
    try:
        db.execute(text("SELECT 1"))
        return ComponentStatus(status="ok")
    except Exception as exc:  # noqa: BLE001 - health checks must never raise
        return ComponentStatus(status="error", detail=str(exc))


def _check_redis() -> ComponentStatus:
    try:
        import redis

        client = redis.from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2)
        client.ping()
        return ComponentStatus(status="ok")
    except Exception as exc:  # noqa: BLE001
        return ComponentStatus(status="error", detail=str(exc))


def _check_worker() -> ComponentStatus:
    try:
        from app.worker.celery_app import celery_app

        replies = celery_app.control.inspect(timeout=1.0).ping() or {}
        if replies:
            return ComponentStatus(status="ok", detail=f"{len(replies)} worker(s) responding")
        return ComponentStatus(status="unknown", detail="No workers responded within timeout")
    except Exception as exc:  # noqa: BLE001
        return ComponentStatus(status="error", detail=str(exc))
