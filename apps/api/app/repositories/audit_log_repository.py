from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.enums import AuditAction
from app.models.audit_log import AuditLog


class AuditLogRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self, *, organization_id: str, actor_user_id: str | None, action: AuditAction, metadata_json: str | None = None
    ) -> AuditLog:
        entry = AuditLog(
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            action=action,
            metadata_json=metadata_json,
        )
        self.db.add(entry)
        self.db.flush()
        return entry

    def list_for_organization(self, organization_id: str, limit: int = 100) -> list[AuditLog]:
        stmt = (
            select(AuditLog)
            .where(AuditLog.organization_id == organization_id)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
        )
        return list(self.db.execute(stmt).scalars().all())
