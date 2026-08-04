"""Centralised, explicit authorization checks.

Every controller that needs an organization-membership or system-admin check
goes through this module, so the rules are defined in exactly one place and
are directly unit-testable without spinning up HTTP.
"""

from sqlalchemy.orm import Session

from app.domain.enums import ADMIN_OR_ABOVE_ROLES, OWNER_ONLY_ROLES, MembershipRole
from app.models.membership import Membership
from app.models.user import User
from app.repositories.organization_repository import MembershipRepository
from app.services.exceptions import PermissionDeniedError


class AuthorizationService:
    def __init__(self, db: Session):
        self.db = db
        self.membership_repo = MembershipRepository(db)

    def require_membership(self, *, user_id: str, organization_id: str) -> Membership:
        membership = self.membership_repo.get(user_id=user_id, organization_id=organization_id)
        if membership is None:
            raise PermissionDeniedError("You are not a member of this organization")
        return membership

    def require_admin_or_above(self, *, user_id: str, organization_id: str) -> Membership:
        membership = self.require_membership(user_id=user_id, organization_id=organization_id)
        if membership.role not in ADMIN_OR_ABOVE_ROLES:
            raise PermissionDeniedError("This action requires an admin or owner role")
        return membership

    def require_owner(self, *, user_id: str, organization_id: str) -> Membership:
        membership = self.require_membership(user_id=user_id, organization_id=organization_id)
        if membership.role not in OWNER_ONLY_ROLES:
            raise PermissionDeniedError("This action requires the owner role")
        return membership

    @staticmethod
    def require_system_admin(user: User) -> None:
        if not user.is_system_admin:
            raise PermissionDeniedError("System administrator privileges are required")

    @staticmethod
    def can_manage_role_change(
        actor_role: MembershipRole, target_role: MembershipRole, new_role: MembershipRole
    ) -> bool:
        # Only owners can create or demote other owners.
        if MembershipRole.OWNER in (target_role, new_role):
            return actor_role == MembershipRole.OWNER
        return actor_role in ADMIN_OR_ABOVE_ROLES
