from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.domain.enums import AuditAction


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    actor_user_id: str | None
    action: AuditAction
    metadata_json: str | None
    created_at: datetime
