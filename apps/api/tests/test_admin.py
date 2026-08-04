from fastapi.testclient import TestClient

from app.repositories.user_repository import UserRepository
from tests.conftest import auth_headers, register_and_login


def make_system_admin(db_session, email: str) -> None:
    user = UserRepository(db_session).get_by_email(email)
    user.is_system_admin = True
    db_session.commit()


def test_regular_user_cannot_access_admin_endpoints(client: TestClient) -> None:
    session = register_and_login(client, email="not-admin@example.com")
    response = client.get("/api/v1/admin/organizations", headers=auth_headers(session["access_token"]))
    assert response.status_code == 403


def test_organization_owner_is_not_automatically_system_admin(client: TestClient) -> None:
    """Being an owner within an organization must not grant cross-tenant
    system-admin access; the two permission systems are independent."""
    owner = register_and_login(client, email="owner-not-sysadmin@example.com")
    client.post("/api/v1/organizations", json={"name": "Org"}, headers=auth_headers(owner["access_token"]))

    response = client.get("/api/v1/admin/users", headers=auth_headers(owner["access_token"]))
    assert response.status_code == 403


def test_system_admin_can_list_all_organizations(client: TestClient, db_session) -> None:
    admin_session = register_and_login(client, email="sysadmin@example.com")
    make_system_admin(db_session, "sysadmin@example.com")

    other_user = register_and_login(client, email="other-org-owner@example.com")
    client.post(
        "/api/v1/organizations", json={"name": "Someone Else's Org"}, headers=auth_headers(other_user["access_token"])
    )

    response = client.get("/api/v1/admin/organizations", headers=auth_headers(admin_session["access_token"]))
    assert response.status_code == 200
    names = [org["name"] for org in response.json()]
    assert "Someone Else's Org" in names


def test_system_admin_can_list_all_users(client: TestClient, db_session) -> None:
    admin_session = register_and_login(client, email="sysadmin2@example.com")
    make_system_admin(db_session, "sysadmin2@example.com")
    register_and_login(client, email="regular-user@example.com")

    response = client.get("/api/v1/admin/users", headers=auth_headers(admin_session["access_token"]))
    assert response.status_code == 200
    emails = [u["email"] for u in response.json()]
    assert "regular-user@example.com" in emails
