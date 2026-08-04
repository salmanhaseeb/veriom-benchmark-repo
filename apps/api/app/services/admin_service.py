"""Internal admin operations. Every method requires system-admin privileges,
enforced here (not just in the route layer) so the check cannot be bypassed
by calling the service directly from another context."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.organization import Organization
from app.models.user import User
from app.services.authorization_service import AuthorizationService


class AdminService:
    def __init__(self, db: Session):
        self.db = db

    def list_all_organizations(self, *, requesting_user: User) -> list[Organization]:
        AuthorizationService.require_system_admin(requesting_user)
        return list(self.db.execute(select(Organization)).scalars().all())

    def list_all_users(self, *, requesting_user: User) -> list[User]:
        AuthorizationService.require_system_admin(requesting_user)
        return list(self.db.execute(select(User)).scalars().all())
