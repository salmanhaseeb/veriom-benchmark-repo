import re
import secrets

from sqlalchemy.orm import Session

from app.domain.enums import AuditAction, MembershipRole
from app.models.membership import Membership
from app.models.organization import Organization
from app.repositories.organization_repository import MembershipRepository, OrganizationRepository
from app.repositories.user_repository import UserRepository
from app.services.audit_service import AuditService
from app.services.authorization_service import AuthorizationService
from app.services.exceptions import ConflictError, NotFoundError, PermissionDeniedError, ValidationFailedError


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "org"
    return f"{base}-{secrets.token_hex(3)}"


class OrganizationService:
    def __init__(self, db: Session):
        self.db = db
        self.org_repo = OrganizationRepository(db)
        self.membership_repo = MembershipRepository(db)
        self.user_repo = UserRepository(db)
        self.authz = AuthorizationService(db)
        self.audit_service = AuditService(db)

    def create_organization(self, *, name: str, owner_user_id: str) -> Organization:
        organization = self.org_repo.create(name=name, slug=_slugify(name))
        self.membership_repo.create(user_id=owner_user_id, organization_id=organization.id, role=MembershipRole.OWNER)
        self.audit_service.record(
            organization_id=organization.id,
            actor_user_id=owner_user_id,
            action=AuditAction.ORGANIZATION_CREATED,
            metadata={"name": name},
        )
        self.db.commit()
        return organization

    def list_user_organizations(self, user_id: str) -> list[Organization]:
        return self.org_repo.list_for_user(user_id)

    def get_organization_for_member(self, *, user_id: str, organization_id: str) -> Organization:
        self.authz.require_membership(user_id=user_id, organization_id=organization_id)
        organization = self.org_repo.get_by_id(organization_id)
        if organization is None:
            raise NotFoundError("Organization not found")
        return organization

    def list_members(self, *, user_id: str, organization_id: str) -> list[Membership]:
        self.authz.require_membership(user_id=user_id, organization_id=organization_id)
        return self.membership_repo.list_for_organization(organization_id)

    def invite_member(
        self, *, actor_user_id: str, organization_id: str, email: str, role: MembershipRole
    ) -> Membership:
        actor_membership = self.authz.require_admin_or_above(user_id=actor_user_id, organization_id=organization_id)
        if not AuthorizationService.can_manage_role_change(actor_membership.role, MembershipRole.MEMBER, role):
            raise PermissionDeniedError("Only an owner can grant the owner role")

        invitee = self.user_repo.get_by_email(email)
        if invitee is None:
            raise NotFoundError("No user with that email exists")
        if self.membership_repo.get(user_id=invitee.id, organization_id=organization_id):
            raise ConflictError("User is already a member of this organization")

        membership = self.membership_repo.create(user_id=invitee.id, organization_id=organization_id, role=role)
        self.audit_service.record(
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            action=AuditAction.MEMBERSHIP_INVITED,
            metadata={"invitee_user_id": invitee.id, "role": role.value},
        )
        self.db.commit()
        return membership

    def update_member_role(
        self, *, actor_user_id: str, organization_id: str, membership_id: str, new_role: MembershipRole
    ) -> Membership:
        actor_membership = self.authz.require_admin_or_above(user_id=actor_user_id, organization_id=organization_id)
        target = self.membership_repo.get_by_id(membership_id)
        if target is None or target.organization_id != organization_id:
            raise NotFoundError("Membership not found")
        if not AuthorizationService.can_manage_role_change(actor_membership.role, target.role, new_role):
            raise PermissionDeniedError("You cannot assign that role")
        if target.role == MembershipRole.OWNER and new_role != MembershipRole.OWNER:
            if self.membership_repo.count_owners(organization_id) <= 1:
                raise ValidationFailedError("An organization must always have at least one owner")

        self.membership_repo.update_role(target, new_role)
        self.audit_service.record(
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            action=AuditAction.MEMBERSHIP_ROLE_CHANGED,
            metadata={"membership_id": membership_id, "new_role": new_role.value},
        )
        self.db.commit()
        return target

    def remove_member(self, *, actor_user_id: str, organization_id: str, membership_id: str) -> None:
        actor_membership = self.authz.require_admin_or_above(user_id=actor_user_id, organization_id=organization_id)
        target = self.membership_repo.get_by_id(membership_id)
        if target is None or target.organization_id != organization_id:
            raise NotFoundError("Membership not found")
        if target.role == MembershipRole.OWNER and actor_membership.role != MembershipRole.OWNER:
            raise PermissionDeniedError("Only an owner can remove another owner")
        if target.role == MembershipRole.OWNER and self.membership_repo.count_owners(organization_id) <= 1:
            raise ValidationFailedError("An organization must always have at least one owner")

        self.membership_repo.delete(target)
        self.audit_service.record(
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            action=AuditAction.MEMBERSHIP_REMOVED,
            metadata={"membership_id": membership_id},
        )
        self.db.commit()
