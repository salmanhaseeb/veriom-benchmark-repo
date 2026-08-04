from sqlalchemy.orm import Session

from app.core.security import (
    TokenType,
    create_access_token,
    create_password_reset_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.domain.enums import AuditAction
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.services.audit_service import AuditService
from app.services.exceptions import AuthenticationError, ConflictError

# Generic message used for both "no such user" and "wrong password" so that
# login responses never reveal whether an email address is registered.
INVALID_CREDENTIALS_MESSAGE = "Invalid email or password"


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.user_repo = UserRepository(db)
        self.audit_service = AuditService(db)

    def register(self, *, email: str, password: str, full_name: str) -> User:
        if self.user_repo.get_by_email(email):
            raise ConflictError("An account with this email already exists")
        user = self.user_repo.create(email=email, password_hash=hash_password(password), full_name=full_name)
        self.db.commit()
        return user

    def authenticate(self, *, email: str, password: str) -> User:
        user = self.user_repo.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            raise AuthenticationError(INVALID_CREDENTIALS_MESSAGE)
        if not user.is_active:
            raise AuthenticationError(INVALID_CREDENTIALS_MESSAGE)
        return user

    def issue_tokens(self, user: User) -> tuple[str, str]:
        return create_access_token(user.id), create_refresh_token(user.id)

    def refresh_access_token(self, refresh_token: str) -> str:
        try:
            payload = decode_token(refresh_token, TokenType.REFRESH)
        except Exception as exc:  # noqa: BLE001 - re-raised as a domain error
            raise AuthenticationError("Invalid or expired refresh token") from exc
        user = self.user_repo.get_by_id(payload["sub"])
        if user is None or not user.is_active:
            raise AuthenticationError("Invalid or expired refresh token")
        return create_access_token(user.id)

    def request_password_reset(self, *, email: str) -> str | None:
        """Returns a reset token if the account exists. Callers must not leak
        account existence to unauthenticated requesters via the HTTP response;
        in production the token would be emailed rather than returned."""
        user = self.user_repo.get_by_email(email)
        if user is None:
            return None
        return create_password_reset_token(user.id)

    def confirm_password_reset(self, *, token: str, new_password: str) -> None:
        try:
            payload = decode_token(token, TokenType.PASSWORD_RESET)
        except Exception as exc:  # noqa: BLE001
            raise AuthenticationError("Invalid or expired reset token") from exc
        user = self.user_repo.get_by_id(payload["sub"])
        if user is None:
            raise AuthenticationError("Invalid or expired reset token")
        self.user_repo.update_password(user, hash_password(new_password))
        self.db.commit()

    def record_login(self, user: User, organization_id: str | None = None) -> None:
        if organization_id:
            self.audit_service.record(
                organization_id=organization_id, actor_user_id=user.id, action=AuditAction.USER_LOGIN
            )
            self.db.commit()
