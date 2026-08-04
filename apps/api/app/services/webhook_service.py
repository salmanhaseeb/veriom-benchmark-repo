import json
import secrets
import time

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.domain.enums import AuditAction, WebhookDeliveryStatus, WebhookEventType
from app.infrastructure.webhook_client import WebhookSenderPort
from app.models.webhook import WebhookDelivery, WebhookEndpoint
from app.repositories.webhook_repository import WebhookDeliveryRepository, WebhookEndpointRepository
from app.services.audit_service import AuditService
from app.services.authorization_service import AuthorizationService
from app.services.exceptions import NotFoundError

settings = get_settings()


class WebhookService:
    def __init__(self, db: Session):
        self.db = db
        self.endpoint_repo = WebhookEndpointRepository(db)
        self.delivery_repo = WebhookDeliveryRepository(db)
        self.authz = AuthorizationService(db)
        self.audit_service = AuditService(db)

    def list_endpoints(self, *, user_id: str, organization_id: str) -> list[WebhookEndpoint]:
        self.authz.require_membership(user_id=user_id, organization_id=organization_id)
        return self.endpoint_repo.list_for_organization(organization_id)

    def register_endpoint(self, *, user_id: str, organization_id: str, url: str) -> WebhookEndpoint:
        self.authz.require_admin_or_above(user_id=user_id, organization_id=organization_id)
        endpoint = self.endpoint_repo.create(organization_id=organization_id, url=url, secret=secrets.token_urlsafe(32))
        self.audit_service.record(
            organization_id=organization_id,
            actor_user_id=user_id,
            action=AuditAction.WEBHOOK_REGISTERED,
            metadata={"endpoint_id": endpoint.id},
        )
        self.db.commit()
        return endpoint

    def delete_endpoint(self, *, user_id: str, organization_id: str, endpoint_id: str) -> None:
        self.authz.require_admin_or_above(user_id=user_id, organization_id=organization_id)
        endpoint = self.endpoint_repo.get_by_id(endpoint_id)
        if endpoint is None or endpoint.organization_id != organization_id:
            raise NotFoundError("Webhook endpoint not found")

        self.endpoint_repo.delete(endpoint)
        self.audit_service.record(
            organization_id=organization_id,
            actor_user_id=user_id,
            action=AuditAction.WEBHOOK_DELETED,
            metadata={"endpoint_id": endpoint_id},
        )
        self.db.commit()


class WebhookDeliveryService:
    """Delivers events to every active endpoint of an organization, with
    bounded retries and a per-attempt timeout. Used by the background worker,
    not by request-handling controllers."""

    def __init__(self, db: Session, sender: WebhookSenderPort):
        self.db = db
        self.sender = sender
        self.endpoint_repo = WebhookEndpointRepository(db)
        self.delivery_repo = WebhookDeliveryRepository(db)

    def deliver_event(self, *, organization_id: str, event_type: WebhookEventType, data: dict) -> list[WebhookDelivery]:
        payload = json.dumps({"event": event_type.value, "data": data})
        deliveries: list[WebhookDelivery] = []

        for endpoint in self.endpoint_repo.list_active_for_organization(organization_id):
            delivery = self.delivery_repo.create(endpoint_id=endpoint.id, event_type=event_type, payload=payload)
            deliveries.append(self._attempt_with_retries(endpoint, delivery, payload))

        self.db.commit()
        return deliveries

    def _attempt_with_retries(
        self, endpoint: WebhookEndpoint, delivery: WebhookDelivery, payload: str
    ) -> WebhookDelivery:
        last_error: str | None = None
        last_status: int | None = None

        for attempt in range(settings.WEBHOOK_MAX_RETRIES):
            self.delivery_repo.record_attempt(delivery)
            result = self.sender.send(
                url=endpoint.url,
                secret=endpoint.secret,
                payload=payload,
                timeout_seconds=settings.WEBHOOK_TIMEOUT_SECONDS,
            )
            last_error, last_status = result.error, result.status_code

            if result.success:
                return self.delivery_repo.mark_outcome(
                    delivery,
                    status=WebhookDeliveryStatus.SUCCEEDED,
                    response_status_code=result.status_code,
                    error=None,
                )

            if attempt < settings.WEBHOOK_MAX_RETRIES - 1:
                time.sleep(min(2**attempt, 8))

        return self.delivery_repo.mark_outcome(
            delivery,
            status=WebhookDeliveryStatus.FAILED,
            response_status_code=last_status,
            error=last_error,
        )
