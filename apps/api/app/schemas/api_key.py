from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ApiKeyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)


class ApiKeyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    name: str
    key_prefix: str
    last_used_at: datetime | None
    revoked_at: datetime | None


class ApiKeyCreateResponse(BaseModel):
    api_key: ApiKeyRead
    plain_key: str = Field(description="Shown once. Store it now; it cannot be retrieved again.")
