from sqlalchemy.orm import Session

from app.core.security import generate_api_key, hash_api_key, verify_api_key
from app.domain.enums import AuditAction
from app.models.api_key import ApiKey
from app.models.organization import Organization
from app.repositories.api_key_repository import ApiKeyRepository
from app.services.audit_service import AuditService
from app.services.authorization_service import AuthorizationService
from app.services.exceptions import NotFoundError


class ApiKeyService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ApiKeyRepository(db)
        self.authz = AuthorizationService(db)
        self.audit_service = AuditService(db)

    def list_keys(self, *, user_id: str, organization_id: str) -> list[ApiKey]:
        self.authz.require_admin_or_above(user_id=user_id, organization_id=organization_id)
        return self.repo.list_for_organization(organization_id)

    def create_key(self, *, user_id: str, organization_id: str, name: str) -> tuple[ApiKey, str]:
        # Only owners can mint API keys: they grant organization-scoped access.
        self.authz.require_owner(user_id=user_id, organization_id=organization_id)

        plain_key, key_prefix = generate_api_key()
        api_key = self.repo.create(
            organization_id=organization_id,
            created_by_user_id=user_id,
            name=name,
            key_prefix=key_prefix,
            key_hash=hash_api_key(plain_key),
        )
        self.audit_service.record(
            organization_id=organization_id,
            actor_user_id=user_id,
            action=AuditAction.API_KEY_CREATED,
            metadata={"api_key_id": api_key.id, "name": name},
        )
        self.db.commit()
        return api_key, plain_key

    def revoke_key(self, *, user_id: str, organization_id: str, api_key_id: str) -> ApiKey:
        self.authz.require_owner(user_id=user_id, organization_id=organization_id)
        api_key = self.repo.get_by_id(api_key_id)
        if api_key is None or api_key.organization_id != organization_id:
            raise NotFoundError("API key not found")

        self.repo.revoke(api_key)
        self.audit_service.record(
            organization_id=organization_id,
            actor_user_id=user_id,
            action=AuditAction.API_KEY_REVOKED,
            metadata={"api_key_id": api_key.id},
        )
        self.db.commit()
        return api_key

    def authenticate_key(self, plain_key: str) -> Organization | None:
        """Used by the API-key auth dependency. Returns the owning organization
        if `plain_key` matches an active key, else None. Never raises on a bad
        key so callers can return a uniform 401."""
        # key_prefix lets us avoid a full-table hash comparison scan in a real
        # deployment; here we still verify via constant-time hash comparison.
        candidate_hash = hash_api_key(plain_key)
        api_key = self.repo.get_by_hash(candidate_hash)
        if api_key is None or not api_key.is_active:
            return None
        if not verify_api_key(plain_key, api_key.key_hash):
            return None
        self.repo.touch_last_used(api_key)
        self.db.commit()
        return api_key.organization
