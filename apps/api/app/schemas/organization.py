from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import MembershipRole


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)


class OrganizationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str


class MembershipRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    organization_id: str
    role: MembershipRole


class MembershipInvite(BaseModel):
    email: str = Field(min_length=1, max_length=255)
    role: MembershipRole = MembershipRole.MEMBER


class MembershipRoleUpdate(BaseModel):
    role: MembershipRole
