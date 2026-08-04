from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.api_key import ApiKeyCreate, ApiKeyCreateResponse, ApiKeyRead
from app.services.api_key_service import ApiKeyService

router = APIRouter(prefix="/organizations/{organization_id}/api-keys", tags=["api-keys"])


@router.get("", response_model=list[ApiKeyRead])
def list_api_keys(organization_id: str, user: CurrentUser, db: DbSession) -> list[ApiKeyRead]:
    keys = ApiKeyService(db).list_keys(user_id=user.id, organization_id=organization_id)
    return [ApiKeyRead.model_validate(k) for k in keys]


@router.post("", response_model=ApiKeyCreateResponse, status_code=status.HTTP_201_CREATED)
def create_api_key(
    organization_id: str, payload: ApiKeyCreate, user: CurrentUser, db: DbSession
) -> ApiKeyCreateResponse:
    api_key, plain_key = ApiKeyService(db).create_key(
        user_id=user.id, organization_id=organization_id, name=payload.name
    )
    return ApiKeyCreateResponse(api_key=ApiKeyRead.model_validate(api_key), plain_key=plain_key)


@router.delete("/{api_key_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_api_key(organization_id: str, api_key_id: str, user: CurrentUser, db: DbSession) -> None:
    ApiKeyService(db).revoke_key(user_id=user.id, organization_id=organization_id, api_key_id=api_key_id)
    return None
