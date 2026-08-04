from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.enums import MembershipRole
from app.models.membership import Membership
from app.models.organization import Organization


class OrganizationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, organization_id: str) -> Organization | None:
        return self.db.get(Organization, organization_id)

    def get_by_slug(self, slug: str) -> Organization | None:
        stmt = select(Organization).where(Organization.slug == slug)
        return self.db.execute(stmt).scalar_one_or_none()

    def create(self, *, name: str, slug: str) -> Organization:
        organization = Organization(name=name, slug=slug)
        self.db.add(organization)
        self.db.flush()
        return organization

    def list_for_user(self, user_id: str) -> list[Organization]:
        stmt = (
            select(Organization)
            .join(Membership, Membership.organization_id == Organization.id)
            .where(Membership.user_id == user_id)
        )
        return list(self.db.execute(stmt).scalars().all())


class MembershipRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, user_id: str, organization_id: str) -> Membership | None:
        stmt = select(Membership).where(Membership.user_id == user_id, Membership.organization_id == organization_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_id(self, membership_id: str) -> Membership | None:
        return self.db.get(Membership, membership_id)

    def create(self, *, user_id: str, organization_id: str, role: MembershipRole) -> Membership:
        membership = Membership(user_id=user_id, organization_id=organization_id, role=role)
        self.db.add(membership)
        self.db.flush()
        return membership

    def list_for_organization(self, organization_id: str) -> list[Membership]:
        stmt = select(Membership).where(Membership.organization_id == organization_id)
        return list(self.db.execute(stmt).scalars().all())

    def update_role(self, membership: Membership, role: MembershipRole) -> Membership:
        membership.role = role
        self.db.flush()
        return membership

    def delete(self, membership: Membership) -> None:
        self.db.delete(membership)
        self.db.flush()

    def count_owners(self, organization_id: str) -> int:
        stmt = select(Membership).where(
            Membership.organization_id == organization_id, Membership.role == MembershipRole.OWNER
        )
        return len(list(self.db.execute(stmt).scalars().all()))
