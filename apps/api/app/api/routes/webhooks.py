from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.webhook import WebhookEndpointCreate, WebhookEndpointRead
from app.services.webhook_service import WebhookService

router = APIRouter(prefix="/organizations/{organization_id}/webhooks", tags=["webhooks"])


@router.get("", response_model=list[WebhookEndpointRead])
def list_webhooks(organization_id: str, user: CurrentUser, db: DbSession) -> list[WebhookEndpointRead]:
    endpoints = WebhookService(db).list_endpoints(user_id=user.id, organization_id=organization_id)
    return [WebhookEndpointRead.model_validate(e) for e in endpoints]


@router.post("", response_model=WebhookEndpointRead, status_code=status.HTTP_201_CREATED)
def register_webhook(
    organization_id: str, payload: WebhookEndpointCreate, user: CurrentUser, db: DbSession
) -> WebhookEndpointRead:
    endpoint = WebhookService(db).register_endpoint(
        user_id=user.id, organization_id=organization_id, url=str(payload.url)
    )
    return WebhookEndpointRead.model_validate(endpoint)


@router.delete("/{endpoint_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_webhook(organization_id: str, endpoint_id: str, user: CurrentUser, db: DbSession) -> None:
    WebhookService(db).delete_endpoint(user_id=user.id, organization_id=organization_id, endpoint_id=endpoint_id)
    return None
