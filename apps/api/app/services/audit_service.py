import json

from sqlalchemy.orm import Session

from app.domain.enums import AuditAction
from app.models.audit_log import AuditLog
from app.repositories.audit_log_repository import AuditLogRepository
from app.services.authorization_service import AuthorizationService


class AuditService:
    def __init__(self, db: Session):
        self.repo = AuditLogRepository(db)
        self.authz = AuthorizationService(db)

    def list_for_organization(self, *, user_id: str, organization_id: str, limit: int = 100) -> list[AuditLog]:
        self.authz.require_membership(user_id=user_id, organization_id=organization_id)
        return self.repo.list_for_organization(organization_id, limit=limit)

    def record(
        self,
        *,
        organization_id: str,
        actor_user_id: str | None,
        action: AuditAction,
        metadata: dict | None = None,
    ) -> None:
        self.repo.create(
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            action=action,
            metadata_json=json.dumps(metadata) if metadata else None,
        )
