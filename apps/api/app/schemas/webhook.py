from pydantic import BaseModel, ConfigDict, HttpUrl

from app.domain.enums import WebhookDeliveryStatus, WebhookEventType


class WebhookEndpointCreate(BaseModel):
    url: HttpUrl


class WebhookEndpointRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    url: str
    is_active: bool


class WebhookDeliveryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    endpoint_id: str
    event_type: WebhookEventType
    status: WebhookDeliveryStatus
    attempts: int
    response_status_code: int | None
    last_error: str | None
