from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import utcnow
from app.models.api_key import ApiKey


class ApiKeyRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, api_key_id: str) -> ApiKey | None:
        return self.db.get(ApiKey, api_key_id)

    def get_by_hash(self, key_hash: str) -> ApiKey | None:
        stmt = select(ApiKey).where(ApiKey.key_hash == key_hash)
        return self.db.execute(stmt).scalar_one_or_none()

    def list_for_organization(self, organization_id: str) -> list[ApiKey]:
        stmt = select(ApiKey).where(ApiKey.organization_id == organization_id)
        return list(self.db.execute(stmt).scalars().all())

    def create(
        self, *, organization_id: str, created_by_user_id: str, name: str, key_prefix: str, key_hash: str
    ) -> ApiKey:
        api_key = ApiKey(
            organization_id=organization_id,
            created_by_user_id=created_by_user_id,
            name=name,
            key_prefix=key_prefix,
            key_hash=key_hash,
        )
        self.db.add(api_key)
        self.db.flush()
        return api_key

    def revoke(self, api_key: ApiKey) -> ApiKey:
        api_key.revoked_at = utcnow()
        self.db.flush()
        return api_key

    def touch_last_used(self, api_key: ApiKey) -> ApiKey:
        api_key.last_used_at = utcnow()
        self.db.flush()
        return api_key
