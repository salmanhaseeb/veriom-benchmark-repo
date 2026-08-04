"""Celery task definitions.

Tasks are thin: they open a DB session, delegate to application services for
any business logic, and translate outcomes into Celery retry/failure
semantics. No query or business rule lives directly in this module.
"""

import logging

from celery.exceptions import MaxRetriesExceededError, SoftTimeLimitExceeded

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.domain.enums import JobStatus, WebhookEventType
from app.infrastructure.storage import get_storage
from app.infrastructure.webhook_client import get_webhook_sender
from app.repositories.document_repository import DocumentRepository, ProcessingJobRepository
from app.repositories.project_repository import ProjectRepository
from app.services.webhook_service import WebhookDeliveryService
from app.worker.celery_app import celery_app

logger = logging.getLogger("app.worker")
settings = get_settings()


@celery_app.task(
    name="app.worker.tasks.process_document",
    bind=True,
    max_retries=settings.CELERY_TASK_MAX_RETRIES,
    soft_time_limit=settings.CELERY_TASK_SOFT_TIME_LIMIT,
    time_limit=settings.CELERY_TASK_TIME_LIMIT,
)
def process_document(self, document_id: str, job_id: str) -> None:
    db = SessionLocal()
    try:
        job_repo = ProcessingJobRepository(db)
        document_repo = DocumentRepository(db)
        project_repo = ProjectRepository(db)

        job = job_repo.get_by_id(job_id)
        document = document_repo.get_by_id(document_id)
        if job is None or document is None:
            logger.error("process_document: job=%s or document=%s not found", job_id, document_id)
            return

        job_repo.mark_processing(job)
        db.commit()

        try:
            _run_processing(document_id=document.id, storage_key=document.storage_key)
        except SoftTimeLimitExceeded as exc:
            raise _RecoverableProcessingError("Processing exceeded the time limit") from exc

        job_repo.mark_completed(job)
        db.commit()

        project = project_repo.get_by_id(document.project_id)
        if project is not None:
            _send_webhook(
                organization_id=project.organization_id,
                event_type=WebhookEventType.DOCUMENT_PROCESSING_COMPLETED,
                data={"document_id": document.id, "job_id": job.id, "status": JobStatus.COMPLETED.value},
            )
    except _RecoverableProcessingError as exc:
        db.rollback()
        try:
            raise self.retry(exc=exc, countdown=min(2**self.request.retries, 30))
        except MaxRetriesExceededError:
            _fail_job(db, job_id=job_id, document_id=document_id, error=str(exc))
    except Exception as exc:  # noqa: BLE001 - unexpected errors still fail the job cleanly
        db.rollback()
        _fail_job(db, job_id=job_id, document_id=document_id, error=str(exc))
        raise
    finally:
        db.close()


class _RecoverableProcessingError(Exception):
    """Raised for transient failures that are worth retrying (e.g. a storage
    backend hiccup), as opposed to permanent failures like invalid content."""


def _run_processing(*, document_id: str, storage_key: str) -> None:
    """Placeholder document-processing step: verifies the stored file is
    readable. A real implementation would extract text, run virus scanning,
    generate thumbnails, etc."""
    storage = get_storage()
    storage.read(key=storage_key)


def _fail_job(db, *, job_id: str, document_id: str, error: str) -> None:
    job_repo = ProcessingJobRepository(db)
    document_repo = DocumentRepository(db)
    project_repo = ProjectRepository(db)

    job = job_repo.get_by_id(job_id)
    if job is None:
        return
    job_repo.mark_failed(job, error_message=error)
    db.commit()

    document = document_repo.get_by_id(document_id)
    if document is None:
        return
    project = project_repo.get_by_id(document.project_id)
    if project is None:
        return
    _send_webhook(
        organization_id=project.organization_id,
        event_type=WebhookEventType.DOCUMENT_PROCESSING_FAILED,
        data={"document_id": document_id, "job_id": job_id, "status": JobStatus.FAILED.value, "error": error},
    )


def _send_webhook(*, organization_id: str, event_type: WebhookEventType, data: dict) -> None:
    db = SessionLocal()
    try:
        delivery_service = WebhookDeliveryService(db, sender=get_webhook_sender())
        delivery_service.deliver_event(organization_id=organization_id, event_type=event_type, data=data)
    except Exception:  # noqa: BLE001 - webhook delivery failures must not break the job outcome
        logger.exception("Failed to deliver webhook for organization %s", organization_id)
    finally:
        db.close()
