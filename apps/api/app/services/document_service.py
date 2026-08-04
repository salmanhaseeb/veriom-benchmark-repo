import uuid

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.domain.enums import AuditAction
from app.infrastructure.storage import StoragePort
from app.infrastructure.task_queue import TaskQueuePort
from app.models.document import Document
from app.models.processing_job import ProcessingJob
from app.repositories.document_repository import DocumentRepository, ProcessingJobRepository
from app.repositories.project_repository import ProjectRepository
from app.services.audit_service import AuditService
from app.services.authorization_service import AuthorizationService
from app.services.exceptions import NotFoundError, ValidationFailedError

settings = get_settings()


class DocumentService:
    def __init__(self, db: Session, storage: StoragePort | None = None, task_queue: TaskQueuePort | None = None):
        self.db = db
        self.storage = storage
        self.task_queue = task_queue
        self.document_repo = DocumentRepository(db)
        self.job_repo = ProcessingJobRepository(db)
        self.project_repo = ProjectRepository(db)
        self.authz = AuthorizationService(db)
        self.audit_service = AuditService(db)

    def _validate_upload(self, *, content_type: str, size_bytes: int) -> None:
        if size_bytes <= 0:
            raise ValidationFailedError("Uploaded file is empty")
        if size_bytes > settings.MAX_UPLOAD_SIZE_BYTES:
            raise ValidationFailedError(
                f"File exceeds the maximum allowed size of {settings.MAX_UPLOAD_SIZE_BYTES} bytes"
            )
        if content_type not in settings.ALLOWED_UPLOAD_CONTENT_TYPES:
            raise ValidationFailedError(f"Content type '{content_type}' is not allowed")

    def list_documents(self, *, user_id: str, organization_id: str, project_id: str) -> list[Document]:
        self.authz.require_membership(user_id=user_id, organization_id=organization_id)
        project = self.project_repo.get_by_id(project_id)
        if project is None or project.organization_id != organization_id:
            raise NotFoundError("Project not found")
        return self.document_repo.list_for_project(project_id)

    def upload_document(
        self,
        *,
        user_id: str,
        organization_id: str,
        project_id: str,
        original_filename: str,
        content_type: str,
        content: bytes,
    ) -> tuple[Document, ProcessingJob]:
        assert self.storage is not None and self.task_queue is not None, "storage and task_queue are required to upload"

        self.authz.require_membership(user_id=user_id, organization_id=organization_id)
        project = self.project_repo.get_by_id(project_id)
        if project is None or project.organization_id != organization_id:
            raise NotFoundError("Project not found")

        self._validate_upload(content_type=content_type, size_bytes=len(content))

        storage_key = f"{organization_id}/{project_id}/{uuid.uuid4()}_{original_filename}"
        self.storage.save(key=storage_key, content=content)

        document = self.document_repo.create(
            project_id=project_id,
            uploaded_by_user_id=user_id,
            original_filename=original_filename,
            content_type=content_type,
            size_bytes=len(content),
            storage_key=storage_key,
        )
        job = self.job_repo.create(document_id=document.id)
        self.db.flush()

        self.audit_service.record(
            organization_id=organization_id,
            actor_user_id=user_id,
            action=AuditAction.DOCUMENT_UPLOADED,
            metadata={"document_id": document.id, "project_id": project_id},
        )
        self.db.commit()

        task_id = self.task_queue.enqueue_document_processing(document_id=document.id, job_id=job.id)
        self.job_repo.set_celery_task_id(job, task_id)
        self.db.commit()

        return document, job
