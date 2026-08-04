"""Outbound webhook delivery adapter.

Isolated behind `WebhookSenderPort` so application services never talk to
`httpx` directly, and so delivery can be mocked in tests without a real
network call.
"""

import hashlib
import hmac
from abc import ABC, abstractmethod
from dataclasses import dataclass

import httpx


@dataclass
class WebhookDeliveryResult:
    success: bool
    status_code: int | None
    error: str | None


class WebhookSenderPort(ABC):
    @abstractmethod
    def send(self, *, url: str, secret: str, payload: str, timeout_seconds: float) -> WebhookDeliveryResult: ...


def sign_payload(secret: str, payload: str) -> str:
    return hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()


class HttpxWebhookSender(WebhookSenderPort):
    def send(self, *, url: str, secret: str, payload: str, timeout_seconds: float) -> WebhookDeliveryResult:
        signature = sign_payload(secret, payload)
        try:
            response = httpx.post(
                url,
                content=payload,
                headers={
                    "Content-Type": "application/json",
                    "X-Webhook-Signature": signature,
                },
                timeout=timeout_seconds,
            )
            success = 200 <= response.status_code < 300
            return WebhookDeliveryResult(success=success, status_code=response.status_code, error=None)
        except httpx.TimeoutException:
            return WebhookDeliveryResult(success=False, status_code=None, error="timeout")
        except httpx.HTTPError as exc:
            return WebhookDeliveryResult(success=False, status_code=None, error=str(exc))


def get_webhook_sender() -> WebhookSenderPort:
    return HttpxWebhookSender()
