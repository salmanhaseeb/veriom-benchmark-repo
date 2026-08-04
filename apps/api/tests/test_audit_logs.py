from fastapi.testclient import TestClient

from tests.conftest import auth_headers, register_and_login


def test_project_creation_is_audit_logged(client: TestClient) -> None:
    owner = register_and_login(client, email="audit-owner@example.com")
    org = client.post(
        "/api/v1/organizations", json={"name": "Audit Org"}, headers=auth_headers(owner["access_token"])
    ).json()
    client.post(
        f"/api/v1/organizations/{org['id']}/projects",
        json={"name": "Audited Project"},
        headers=auth_headers(owner["access_token"]),
    )

    response = client.get(f"/api/v1/organizations/{org['id']}/audit-logs", headers=auth_headers(owner["access_token"]))
    assert response.status_code == 200
    actions = [entry["action"] for entry in response.json()]
    assert "organization.created" in actions
    assert "project.created" in actions


def test_non_member_cannot_read_audit_logs(client: TestClient) -> None:
    owner = register_and_login(client, email="audit-owner2@example.com")
    org = client.post(
        "/api/v1/organizations", json={"name": "Audit Org 2"}, headers=auth_headers(owner["access_token"])
    ).json()
    outsider = register_and_login(client, email="audit-outsider@example.com")

    response = client.get(
        f"/api/v1/organizations/{org['id']}/audit-logs", headers=auth_headers(outsider["access_token"])
    )
    assert response.status_code == 403


def test_membership_change_is_audit_logged(client: TestClient) -> None:
    owner = register_and_login(client, email="audit-owner3@example.com")
    org = client.post(
        "/api/v1/organizations", json={"name": "Audit Org 3"}, headers=auth_headers(owner["access_token"])
    ).json()
    register_and_login(client, email="audit-invitee@example.com")
    client.post(
        f"/api/v1/organizations/{org['id']}/members",
        json={"email": "audit-invitee@example.com", "role": "member"},
        headers=auth_headers(owner["access_token"]),
    )

    response = client.get(f"/api/v1/organizations/{org['id']}/audit-logs", headers=auth_headers(owner["access_token"]))
    actions = [entry["action"] for entry in response.json()]
    assert "membership.invited" in actions
