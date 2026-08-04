from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery("veriom_worker")
celery_app.conf.update(
    broker_url=settings.celery_broker_url,
    result_backend=settings.celery_result_backend,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_track_started=True,
    task_time_limit=settings.CELERY_TASK_TIME_LIMIT,
    task_soft_time_limit=settings.CELERY_TASK_SOFT_TIME_LIMIT,
    worker_hijack_root_logger=False,
    broker_connection_retry_on_startup=True,
)

celery_app.autodiscover_tasks(["app.worker"])

# Ensure task modules are registered when the worker process starts.
from app.worker import tasks  # noqa: E402,F401
