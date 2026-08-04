from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.enums import WebhookDeliveryStatus, WebhookEventType
from app.models.webhook import WebhookDelivery, WebhookEndpoint


class WebhookEndpointRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, endpoint_id: str) -> WebhookEndpoint | None:
        return self.db.get(WebhookEndpoint, endpoint_id)

    def list_active_for_organization(self, organization_id: str) -> list[WebhookEndpoint]:
        stmt = select(WebhookEndpoint).where(
            WebhookEndpoint.organization_id == organization_id, WebhookEndpoint.is_active.is_(True)
        )
        return list(self.db.execute(stmt).scalars().all())

    def list_for_organization(self, organization_id: str) -> list[WebhookEndpoint]:
        stmt = select(WebhookEndpoint).where(WebhookEndpoint.organization_id == organization_id)
        return list(self.db.execute(stmt).scalars().all())

    def create(self, *, organization_id: str, url: str, secret: str) -> WebhookEndpoint:
        endpoint = WebhookEndpoint(organization_id=organization_id, url=url, secret=secret)
        self.db.add(endpoint)
        self.db.flush()
        return endpoint

    def delete(self, endpoint: WebhookEndpoint) -> None:
        self.db.delete(endpoint)
        self.db.flush()


class WebhookDeliveryRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, *, endpoint_id: str, event_type: WebhookEventType, payload: str) -> WebhookDelivery:
        delivery = WebhookDelivery(endpoint_id=endpoint_id, event_type=event_type, payload=payload)
        self.db.add(delivery)
        self.db.flush()
        return delivery

    def record_attempt(self, delivery: WebhookDelivery) -> WebhookDelivery:
        """Called once per individual send attempt, so `attempts` reflects the
        real number of HTTP calls made, not just the number of times the
        overall delivery (with its internal retry loop) was invoked."""
        delivery.attempts += 1
        self.db.flush()
        return delivery

    def mark_outcome(
        self,
        delivery: WebhookDelivery,
        *,
        status: WebhookDeliveryStatus,
        response_status_code: int | None,
        error: str | None,
    ) -> WebhookDelivery:
        delivery.status = status
        delivery.response_status_code = response_status_code
        delivery.last_error = error
        self.db.flush()
        return delivery
