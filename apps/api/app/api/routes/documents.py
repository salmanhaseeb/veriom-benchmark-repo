from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.api.deps import CurrentUser, DbSession, StorageDep, TaskQueueDep
from app.core.config import get_settings
from app.schemas.document import DocumentRead, DocumentUploadResponse, ProcessingJobRead
from app.services.document_service import DocumentService

router = APIRouter(prefix="/organizations/{organization_id}/projects/{project_id}/documents", tags=["documents"])
settings = get_settings()


@router.get("", response_model=list[DocumentRead])
def list_documents(organization_id: str, project_id: str, user: CurrentUser, db: DbSession) -> list[DocumentRead]:
    service = DocumentService(db)
    documents = service.list_documents(user_id=user.id, organization_id=organization_id, project_id=project_id)
    return [DocumentRead.model_validate(d) for d in documents]


@router.post("", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    organization_id: str,
    project_id: str,
    user: CurrentUser,
    db: DbSession,
    storage: StorageDep,
    task_queue: TaskQueueDep,
    file: UploadFile = File(...),
) -> DocumentUploadResponse:
    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File too large")

    service = DocumentService(db, storage=storage, task_queue=task_queue)
    document, job = service.upload_document(
        user_id=user.id,
        organization_id=organization_id,
        project_id=project_id,
        original_filename=file.filename or "unnamed",
        content_type=file.content_type or "application/octet-stream",
        content=content,
    )
    return DocumentUploadResponse(
        document=DocumentRead.model_validate(document),
        processing_job=ProcessingJobRead.model_validate(job),
    )
