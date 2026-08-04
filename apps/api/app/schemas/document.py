from pydantic import BaseModel, ConfigDict

from app.domain.enums import JobStatus


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    uploaded_by_user_id: str
    original_filename: str
    content_type: str
    size_bytes: int


class ProcessingJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    status: JobStatus
    attempts: int
    error_message: str | None


class DocumentUploadResponse(BaseModel):
    document: DocumentRead
    processing_job: ProcessingJobRead
