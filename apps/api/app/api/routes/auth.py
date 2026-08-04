from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.user import (
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshTokenRequest,
    TokenPair,
    UserLogin,
    UserRead,
    UserRegister,
)
from app.services.auth_service import AuthService
from app.services.organization_service import OrganizationService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: DbSession) -> UserRead:
    user = AuthService(db).register(email=payload.email, password=payload.password, full_name=payload.full_name)
    return UserRead.model_validate(user)


@router.post("/login", response_model=TokenPair)
def login(payload: UserLogin, db: DbSession) -> TokenPair:
    auth_service = AuthService(db)
    user = auth_service.authenticate(email=payload.email, password=payload.password)
    access_token, refresh_token = auth_service.issue_tokens(user)

    # Login is a security-relevant event; record it against every organization
    # the user belongs to since audit logs are scoped per-organization.
    for organization in OrganizationService(db).list_user_organizations(user.id):
        auth_service.record_login(user, organization_id=organization.id)

    return TokenPair(access_token=access_token, refresh_token=refresh_token)


@router.post("/refresh", response_model=TokenPair)
def refresh(payload: RefreshTokenRequest, db: DbSession) -> TokenPair:
    auth_service = AuthService(db)
    access_token = auth_service.refresh_access_token(payload.refresh_token)
    return TokenPair(access_token=access_token, refresh_token=payload.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(_user: CurrentUser) -> None:
    # Tokens are short-lived JWTs; logout is a client-side discard of the
    # token pair. A production system would additionally track a revocation
    # list keyed by the token's `jti` claim.
    return None


@router.post("/password-reset/request", status_code=status.HTTP_202_ACCEPTED)
def request_password_reset(payload: PasswordResetRequest, db: DbSession) -> dict:
    # Always return the same generic response regardless of whether the
    # account exists, so this endpoint cannot be used to enumerate emails.
    AuthService(db).request_password_reset(email=payload.email)
    return {"detail": "If an account with that email exists, a reset link has been sent."}


@router.post("/password-reset/confirm", status_code=status.HTTP_204_NO_CONTENT)
def confirm_password_reset(payload: PasswordResetConfirm, db: DbSession) -> None:
    AuthService(db).confirm_password_reset(token=payload.token, new_password=payload.new_password)
    return None


@router.get("/me", response_model=UserRead)
def get_me(user: CurrentUser) -> UserRead:
    return UserRead.model_validate(user)
