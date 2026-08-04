from fastapi.testclient import TestClient

from tests.conftest import auth_headers, register_and_login


def setup_org(client: TestClient) -> dict:
    owner = register_and_login(client, email="key-owner@example.com")
    org = client.post(
        "/api/v1/organizations", json={"name": "Key Org"}, headers=auth_headers(owner["access_token"])
    ).json()
    member = register_and_login(client, email="key-member@example.com")
    client.post(
        f"/api/v1/organizations/{org['id']}/members",
        json={"email": "key-member@example.com", "role": "member"},
        headers=auth_headers(owner["access_token"]),
    )
    return {"owner": owner, "member": member, "org": org}


def test_owner_can_create_api_key_and_sees_plain_key_once(client: TestClient) -> None:
    ctx = setup_org(client)
    response = client.post(
        f"/api/v1/organizations/{ctx['org']['id']}/api-keys",
        json={"name": "CI key"},
        headers=auth_headers(ctx["owner"]["access_token"]),
    )
    assert response.status_code == 201
    body = response.json()
    assert body["plain_key"].startswith("vbs_")
    assert body["api_key"]["key_prefix"] == body["plain_key"][: len(body["api_key"]["key_prefix"])]


def test_created_api_key_is_not_returned_again_on_list(client: TestClient) -> None:
    ctx = setup_org(client)
    created = client.post(
        f"/api/v1/organizations/{ctx['org']['id']}/api-keys",
        json={"name": "CI key"},
        headers=auth_headers(ctx["owner"]["access_token"]),
    ).json()

    listing = client.get(
        f"/api/v1/organizations/{ctx['org']['id']}/api-keys", headers=auth_headers(ctx["owner"]["access_token"])
    )
    assert listing.status_code == 200
    for key in listing.json():
        assert "plain_key" not in key
        assert "key_hash" not in key
    assert listing.json()[0]["id"] == created["api_key"]["id"]


def test_member_cannot_create_api_key(client: TestClient) -> None:
    ctx = setup_org(client)
    response = client.post(
        f"/api/v1/organizations/{ctx['org']['id']}/api-keys",
        json={"name": "Should fail"},
        headers=auth_headers(ctx["member"]["access_token"]),
    )
    assert response.status_code == 403


def test_owner_can_revoke_api_key(client: TestClient) -> None:
    ctx = setup_org(client)
    created = client.post(
        f"/api/v1/organizations/{ctx['org']['id']}/api-keys",
        json={"name": "To revoke"},
        headers=auth_headers(ctx["owner"]["access_token"]),
    ).json()

    revoke = client.delete(
        f"/api/v1/organizations/{ctx['org']['id']}/api-keys/{created['api_key']['id']}",
        headers=auth_headers(ctx["owner"]["access_token"]),
    )
    assert revoke.status_code == 204

    listing = client.get(
        f"/api/v1/organizations/{ctx['org']['id']}/api-keys", headers=auth_headers(ctx["owner"]["access_token"])
    ).json()
    assert listing[0]["revoked_at"] is not None


def test_member_cannot_revoke_api_key(client: TestClient) -> None:
    ctx = setup_org(client)
    created = client.post(
        f"/api/v1/organizations/{ctx['org']['id']}/api-keys",
        json={"name": "To revoke"},
        headers=auth_headers(ctx["owner"]["access_token"]),
    ).json()

    revoke = client.delete(
        f"/api/v1/organizations/{ctx['org']['id']}/api-keys/{created['api_key']['id']}",
        headers=auth_headers(ctx["member"]["access_token"]),
    )
    assert revoke.status_code == 403


def test_revoked_api_key_no_longer_authenticates(client: TestClient, db_session) -> None:
    from app.services.api_key_service import ApiKeyService

    ctx = setup_org(client)
    created = client.post(
        f"/api/v1/organizations/{ctx['org']['id']}/api-keys",
        json={"name": "Auth test"},
        headers=auth_headers(ctx["owner"]["access_token"]),
    ).json()
    plain_key = created["plain_key"]

    service = ApiKeyService(db_session)
    assert service.authenticate_key(plain_key) is not None

    client.delete(
        f"/api/v1/organizations/{ctx['org']['id']}/api-keys/{created['api_key']['id']}",
        headers=auth_headers(ctx["owner"]["access_token"]),
    )
    assert service.authenticate_key(plain_key) is None
