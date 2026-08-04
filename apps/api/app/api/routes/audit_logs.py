from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.audit_log import AuditLogRead
from app.services.audit_service import AuditService

router = APIRouter(prefix="/organizations/{organization_id}/audit-logs", tags=["audit-logs"])


@router.get("", response_model=list[AuditLogRead])
def list_audit_logs(organization_id: str, user: CurrentUser, db: DbSession) -> list[AuditLogRead]:
    logs = AuditService(db).list_for_organization(user_id=user.id, organization_id=organization_id)
    return [AuditLogRead.model_validate(log) for log in logs]
