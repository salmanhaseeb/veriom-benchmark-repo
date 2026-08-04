from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.enums import JobStatus
from app.models.document import Document
from app.models.processing_job import ProcessingJob


class DocumentRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, document_id: str) -> Document | None:
        return self.db.get(Document, document_id)

    def list_for_project(self, project_id: str) -> list[Document]:
        stmt = select(Document).where(Document.project_id == project_id)
        return list(self.db.execute(stmt).scalars().all())

    def create(
        self,
        *,
        project_id: str,
        uploaded_by_user_id: str,
        original_filename: str,
        content_type: str,
        size_bytes: int,
        storage_key: str,
    ) -> Document:
        document = Document(
            project_id=project_id,
            uploaded_by_user_id=uploaded_by_user_id,
            original_filename=original_filename,
            content_type=content_type,
            size_bytes=size_bytes,
            storage_key=storage_key,
        )
        self.db.add(document)
        self.db.flush()
        return document


class ProcessingJobRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, job_id: str) -> ProcessingJob | None:
        return self.db.get(ProcessingJob, job_id)

    def create(self, *, document_id: str) -> ProcessingJob:
        job = ProcessingJob(document_id=document_id, status=JobStatus.QUEUED)
        self.db.add(job)
        self.db.flush()
        return job

    def set_celery_task_id(self, job: ProcessingJob, celery_task_id: str) -> ProcessingJob:
        job.celery_task_id = celery_task_id
        self.db.flush()
        return job

    def mark_processing(self, job: ProcessingJob) -> ProcessingJob:
        job.status = JobStatus.PROCESSING
        job.attempts += 1
        self.db.flush()
        return job

    def mark_completed(self, job: ProcessingJob) -> ProcessingJob:
        job.status = JobStatus.COMPLETED
        job.error_message = None
        self.db.flush()
        return job

    def mark_failed(self, job: ProcessingJob, error_message: str) -> ProcessingJob:
        job.status = JobStatus.FAILED
        job.error_message = error_message
        self.db.flush()
        return job
