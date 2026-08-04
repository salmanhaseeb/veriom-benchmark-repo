from fastapi.testclient import TestClient

from tests.conftest import auth_headers, register_and_login


def setup_org_with_member(client: TestClient) -> dict:
    owner = register_and_login(client, email="proj-owner@example.com")
    org = client.post("/api/v1/organizations", json={"name": "Proj Org"}, headers=auth_headers(owner["access_token"]))
    org = org.json()

    member = register_and_login(client, email="proj-member@example.com")
    client.post(
        f"/api/v1/organizations/{org['id']}/members",
        json={"email": "proj-member@example.com", "role": "member"},
        headers=auth_headers(owner["access_token"]),
    )
    return {"owner": owner, "member": member, "org": org}


def test_member_can_create_and_view_project(client: TestClient) -> None:
    ctx = setup_org_with_member(client)
    response = client.post(
        f"/api/v1/organizations/{ctx['org']['id']}/projects",
        json={"name": "New Project", "description": "A test project"},
        headers=auth_headers(ctx["member"]["access_token"]),
    )
    assert response.status_code == 201
    project = response.json()
    assert project["status"] == "active"

    fetched = client.get(
        f"/api/v1/organizations/{ctx['org']['id']}/projects/{project['id']}",
        headers=auth_headers(ctx["member"]["access_token"]),
    )
    assert fetched.status_code == 200


def test_project_update_changes_fields(client: TestClient) -> None:
    ctx = setup_org_with_member(client)
    created = client.post(
        f"/api/v1/organizations/{ctx['org']['id']}/projects",
        json={"name": "Original Name"},
        headers=auth_headers(ctx["owner"]["access_token"]),
    ).json()

    updated = client.patch(
        f"/api/v1/organizations/{ctx['org']['id']}/projects/{created['id']}",
        json={"name": "Renamed"},
        headers=auth_headers(ctx["owner"]["access_token"]),
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Renamed"


def test_member_cannot_archive_project(client: TestClient) -> None:
    """Archiving requires admin-or-above; a plain member must be refused."""
    ctx = setup_org_with_member(client)
    project = client.post(
        f"/api/v1/organizations/{ctx['org']['id']}/projects",
        json={"name": "To Archive"},
        headers=auth_headers(ctx["owner"]["access_token"]),
    ).json()

    response = client.post(
        f"/api/v1/organizations/{ctx['org']['id']}/projects/{project['id']}/archive",
        headers=auth_headers(ctx["member"]["access_token"]),
    )
    assert response.status_code == 403


def test_owner_can_archive_project(client: TestClient) -> None:
    ctx = setup_org_with_member(client)
    project = client.post(
        f"/api/v1/organizations/{ctx['org']['id']}/projects",
        json={"name": "To Archive"},
        headers=auth_headers(ctx["owner"]["access_token"]),
    ).json()

    response = client.post(
        f"/api/v1/organizations/{ctx['org']['id']}/projects/{project['id']}/archive",
        headers=auth_headers(ctx["owner"]["access_token"]),
    )
    assert response.status_code == 200
    assert response.json()["status"] == "archived"


def test_non_member_cannot_create_project(client: TestClient) -> None:
    ctx = setup_org_with_member(client)
    outsider = register_and_login(client, email="proj-outsider@example.com")

    response = client.post(
        f"/api/v1/organizations/{ctx['org']['id']}/projects",
        json={"name": "Should Fail"},
        headers=auth_headers(outsider["access_token"]),
    )
    assert response.status_code == 403
