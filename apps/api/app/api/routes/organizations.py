from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.organization import (
    MembershipInvite,
    MembershipRead,
    MembershipRoleUpdate,
    OrganizationCreate,
    OrganizationRead,
)
from app.services.organization_service import OrganizationService

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.post("", response_model=OrganizationRead, status_code=status.HTTP_201_CREATED)
def create_organization(payload: OrganizationCreate, user: CurrentUser, db: DbSession) -> OrganizationRead:
    organization = OrganizationService(db).create_organization(name=payload.name, owner_user_id=user.id)
    return OrganizationRead.model_validate(organization)


@router.get("", response_model=list[OrganizationRead])
def list_organizations(user: CurrentUser, db: DbSession) -> list[OrganizationRead]:
    organizations = OrganizationService(db).list_user_organizations(user.id)
    return [OrganizationRead.model_validate(org) for org in organizations]


@router.get("/{organization_id}", response_model=OrganizationRead)
def get_organization(organization_id: str, user: CurrentUser, db: DbSession) -> OrganizationRead:
    organization = OrganizationService(db).get_organization_for_member(user_id=user.id, organization_id=organization_id)
    return OrganizationRead.model_validate(organization)


@router.get("/{organization_id}/members", response_model=list[MembershipRead])
def list_members(organization_id: str, user: CurrentUser, db: DbSession) -> list[MembershipRead]:
    members = OrganizationService(db).list_members(user_id=user.id, organization_id=organization_id)
    return [MembershipRead.model_validate(m) for m in members]


@router.post("/{organization_id}/members", response_model=MembershipRead, status_code=status.HTTP_201_CREATED)
def invite_member(organization_id: str, payload: MembershipInvite, user: CurrentUser, db: DbSession) -> MembershipRead:
    membership = OrganizationService(db).invite_member(
        actor_user_id=user.id, organization_id=organization_id, email=payload.email, role=payload.role
    )
    return MembershipRead.model_validate(membership)


@router.patch("/{organization_id}/members/{membership_id}", response_model=MembershipRead)
def update_member_role(
    organization_id: str, membership_id: str, payload: MembershipRoleUpdate, user: CurrentUser, db: DbSession
) -> MembershipRead:
    membership = OrganizationService(db).update_member_role(
        actor_user_id=user.id,
        organization_id=organization_id,
        membership_id=membership_id,
        new_role=payload.role,
    )
    return MembershipRead.model_validate(membership)


@router.delete("/{organization_id}/members/{membership_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(organization_id: str, membership_id: str, user: CurrentUser, db: DbSession) -> None:
    OrganizationService(db).remove_member(
        actor_user_id=user.id, organization_id=organization_id, membership_id=membership_id
    )
    return None
