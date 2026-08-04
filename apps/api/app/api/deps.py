from collections.abc import Generator
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import TokenType, decode_token
from app.db.session import get_db as _get_db
from app.infrastructure.storage import StoragePort, get_storage
from app.infrastructure.task_queue import TaskQueuePort, get_task_queue
from app.infrastructure.webhook_client import WebhookSenderPort, get_webhook_sender
from app.models.user import User
from app.repositories.organization_repository import MembershipRepository
from app.repositories.user_repository import UserRepository
from app.services.exceptions import PermissionDeniedError

bearer_scheme = HTTPBearer(auto_error=False)


def get_db() -> Generator[Session, None, None]:
    yield from _get_db()


DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> User:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    try:
        payload = decode_token(credentials.credentials, TokenType.ACCESS)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token") from exc

    user = UserRepository(db).get_by_id(payload["sub"])
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_storage_dep() -> StoragePort:
    return get_storage()


def get_task_queue_dep() -> TaskQueuePort:
    return get_task_queue()


def get_webhook_sender_dep() -> WebhookSenderPort:
    return get_webhook_sender()


StorageDep = Annotated[StoragePort, Depends(get_storage_dep)]
TaskQueueDep = Annotated[TaskQueuePort, Depends(get_task_queue_dep)]
WebhookSenderDep = Annotated[WebhookSenderPort, Depends(get_webhook_sender_dep)]


def require_system_admin(user: CurrentUser) -> User:
    if not user.is_system_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="System administrator privileges required")
    return user


SystemAdminUser = Annotated[User, Depends(require_system_admin)]


def require_organization_member(organization_id: str, db: Session, user: User) -> None:
    """Shared by routes that also need the DB session outside FastAPI's
    dependency graph (e.g. inside a path-parameter-driven check)."""
    membership = MembershipRepository(db).get(user_id=user.id, organization_id=organization_id)
    if membership is None:
        raise PermissionDeniedError("You are not a member of this organization")
