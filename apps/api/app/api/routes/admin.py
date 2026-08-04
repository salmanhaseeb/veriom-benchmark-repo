"""Internal system-admin endpoints. Gated by `SystemAdminUser`, an explicit
dependency that checks `User.is_system_admin` server-side — never by hiding
navigation on the frontend."""

from fastapi import APIRouter

from app.api.deps import DbSession, SystemAdminUser
from app.schemas.organization import OrganizationRead
from app.schemas.user import UserRead
from app.services.admin_service import AdminService

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/organizations", response_model=list[OrganizationRead])
def admin_list_organizations(admin_user: SystemAdminUser, db: DbSession) -> list[OrganizationRead]:
    organizations = AdminService(db).list_all_organizations(requesting_user=admin_user)
    return [OrganizationRead.model_validate(o) for o in organizations]


@router.get("/users", response_model=list[UserRead])
def admin_list_users(admin_user: SystemAdminUser, db: DbSession) -> list[UserRead]:
    users = AdminService(db).list_all_users(requesting_user=admin_user)
    return [UserRead.model_validate(u) for u in users]
