from fastapi.testclient import TestClient

from app.domain.enums import WebhookEventType
from tests.conftest import auth_headers, register_and_login


def setup_org(client: TestClient) -> dict:
    owner = register_and_login(client, email="hook-owner@example.com")
    org = client.post(
        "/api/v1/organizations", json={"name": "Hook Org"}, headers=auth_headers(owner["access_token"])
    ).json()
    member = register_and_login(client, email="hook-member@example.com")
    client.post(
        f"/api/v1/organizations/{org['id']}/members",
        json={"email": "hook-member@example.com", "role": "member"},
        headers=auth_headers(owner["access_token"]),
    )
    return {"owner": owner, "member": member, "org": org}


def test_admin_can_register_webhook(client: TestClient) -> None:
    ctx = setup_org(client)
    response = client.post(
        f"/api/v1/organizations/{ctx['org']['id']}/webhooks",
        json={"url": "https://example.com/webhook"},
        headers=auth_headers(ctx["owner"]["access_token"]),
    )
    assert response.status_code == 201
    assert response.json()["url"] == "https://example.com/webhook"
    assert response.json()["is_active"] is True


def test_member_cannot_register_webhook(client: TestClient) -> None:
    ctx = setup_org(client)
    response = client.post(
        f"/api/v1/organizations/{ctx['org']['id']}/webhooks",
        json={"url": "https://example.com/webhook"},
        headers=auth_headers(ctx["member"]["access_token"]),
    )
    assert response.status_code == 403


def test_member_can_list_webhooks(client: TestClient) -> None:
    ctx = setup_org(client)
    client.post(
        f"/api/v1/organizations/{ctx['org']['id']}/webhooks",
        json={"url": "https://example.com/webhook"},
        headers=auth_headers(ctx["owner"]["access_token"]),
    )
    response = client.get(
        f"/api/v1/organizations/{ctx['org']['id']}/webhooks", headers=auth_headers(ctx["member"]["access_token"])
    )
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_admin_can_delete_webhook(client: TestClient) -> None:
    ctx = setup_org(client)
    created = client.post(
        f"/api/v1/organizations/{ctx['org']['id']}/webhooks",
        json={"url": "https://example.com/webhook"},
        headers=auth_headers(ctx["owner"]["access_token"]),
    ).json()

    response = client.delete(
        f"/api/v1/organizations/{ctx['org']['id']}/webhooks/{created['id']}",
        headers=auth_headers(ctx["owner"]["access_token"]),
    )
    assert response.status_code == 204


def test_webhook_delivery_records_success(db_session, fake_webhook_sender) -> None:
    from app.models.organization import Organization
    from app.repositories.webhook_repository import WebhookEndpointRepository
    from app.services.webhook_service import WebhookDeliveryService

    org = Organization(name="Delivery Org", slug="delivery-org")
    db_session.add(org)
    db_session.flush()
    WebhookEndpointRepository(db_session).create(organization_id=org.id, url="https://example.com/ok", secret="s")
    db_session.commit()

    deliveries = WebhookDeliveryService(db_session, sender=fake_webhook_sender).deliver_event(
        organization_id=org.id,
        event_type=WebhookEventType.DOCUMENT_PROCESSING_COMPLETED,
        data={"document_id": "doc-1"},
    )
    assert len(deliveries) == 1
    assert deliveries[0].status.value == "succeeded"
    assert deliveries[0].attempts == 1


def test_webhook_delivery_retries_then_records_failure(db_session, monkeypatch) -> None:
    import app.services.webhook_service as webhook_service_module
    from app.models.organization import Organization
    from app.repositories.webhook_repository import WebhookEndpointRepository
    from app.services.webhook_service import WebhookDeliveryService
    from tests.conftest import FakeWebhookSender

    monkeypatch.setattr(webhook_service_module.time, "sleep", lambda seconds: None)

    org = Organization(name="Failing Org", slug="failing-org")
    db_session.add(org)
    db_session.flush()
    WebhookEndpointRepository(db_session).create(organization_id=org.id, url="https://example.com/down", secret="s")
    db_session.commit()

    failing_sender = FakeWebhookSender(succeed=False)
    deliveries = WebhookDeliveryService(db_session, sender=failing_sender).deliver_event(
        organization_id=org.id,
        event_type=WebhookEventType.DOCUMENT_PROCESSING_FAILED,
        data={"document_id": "doc-2"},
    )
    assert len(deliveries) == 1
    assert deliveries[0].status.value == "failed"
    # Bounded retries: exactly WEBHOOK_MAX_RETRIES attempts, not unbounded.
    from app.core.config import get_settings

    assert deliveries[0].attempts == get_settings().WEBHOOK_MAX_RETRIES
    assert len(failing_sender.calls) == get_settings().WEBHOOK_MAX_RETRIES
