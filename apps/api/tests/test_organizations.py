from fastapi.testclient import TestClient

from tests.conftest import auth_headers, register_and_login


def create_org(client: TestClient, token: str, name: str = "Acme Inc") -> dict:
    response = client.post("/api/v1/organizations", json={"name": name}, headers=auth_headers(token))
    assert response.status_code == 201, response.text
    return response.json()


def test_creating_organization_makes_creator_owner(client: TestClient) -> None:
    session = register_and_login(client, email="owner@example.com")
    org = create_org(client, session["access_token"])

    members = client.get(f"/api/v1/organizations/{org['id']}/members", headers=auth_headers(session["access_token"]))
    assert members.status_code == 200
    roles = {m["user_id"]: m["role"] for m in members.json()}
    assert roles[session["user"]["id"]] == "owner"


def test_user_can_belong_to_multiple_organizations(client: TestClient) -> None:
    session = register_and_login(client, email="multi@example.com")
    token = session["access_token"]
    create_org(client, token, name="Org One")
    create_org(client, token, name="Org Two")

    response = client.get("/api/v1/organizations", headers=auth_headers(token))
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_non_member_cannot_view_organization(client: TestClient) -> None:
    owner = register_and_login(client, email="org-owner@example.com")
    org = create_org(client, owner["access_token"])

    outsider = register_and_login(client, email="outsider@example.com")
    response = client.get(f"/api/v1/organizations/{org['id']}", headers=auth_headers(outsider["access_token"]))
    assert response.status_code == 403


def test_owner_can_invite_member_with_role(client: TestClient) -> None:
    owner = register_and_login(client, email="inviter@example.com")
    org = create_org(client, owner["access_token"])
    invitee = register_and_login(client, email="invitee@example.com")

    response = client.post(
        f"/api/v1/organizations/{org['id']}/members",
        json={"email": "invitee@example.com", "role": "member"},
        headers=auth_headers(owner["access_token"]),
    )
    assert response.status_code == 201
    assert response.json()["role"] == "member"
    assert response.json()["user_id"] == invitee["user"]["id"]


def test_regular_member_cannot_invite_others(client: TestClient) -> None:
    owner = register_and_login(client, email="owner2@example.com")
    org = create_org(client, owner["access_token"])
    member = register_and_login(client, email="member2@example.com")
    client.post(
        f"/api/v1/organizations/{org['id']}/members",
        json={"email": "member2@example.com", "role": "member"},
        headers=auth_headers(owner["access_token"]),
    )
    register_and_login(client, email="third@example.com")

    response = client.post(
        f"/api/v1/organizations/{org['id']}/members",
        json={"email": "third@example.com", "role": "member"},
        headers=auth_headers(member["access_token"]),
    )
    assert response.status_code == 403


def test_member_cannot_grant_owner_role(client: TestClient) -> None:
    owner = register_and_login(client, email="owner3@example.com")
    org = create_org(client, owner["access_token"])
    admin = register_and_login(client, email="admin3@example.com")
    invite = client.post(
        f"/api/v1/organizations/{org['id']}/members",
        json={"email": "admin3@example.com", "role": "admin"},
        headers=auth_headers(owner["access_token"]),
    )
    membership_id = invite.json()["id"]

    response = client.patch(
        f"/api/v1/organizations/{org['id']}/members/{membership_id}",
        json={"role": "owner"},
        headers=auth_headers(admin["access_token"]),
    )
    # Promoting anyone to owner is an owner-only action, even for an admin.
    assert response.status_code == 403


def test_organization_must_always_keep_one_owner(client: TestClient) -> None:
    owner = register_and_login(client, email="lastowner@example.com")
    org = create_org(client, owner["access_token"])

    members = client.get(f"/api/v1/organizations/{org['id']}/members", headers=auth_headers(owner["access_token"]))
    owner_membership_id = members.json()[0]["id"]

    response = client.patch(
        f"/api/v1/organizations/{org['id']}/members/{owner_membership_id}",
        json={"role": "member"},
        headers=auth_headers(owner["access_token"]),
    )
    assert response.status_code == 422


def test_organization_a_cannot_access_organization_b_data(client: TestClient) -> None:
    """The core tenant-isolation guarantee: a member of Organization A must
    never be able to read Organization B's projects, even by guessing IDs."""
    user_a = register_and_login(client, email="tenant-a@example.com")
    org_a = create_org(client, user_a["access_token"], name="Tenant A")

    user_b = register_and_login(client, email="tenant-b@example.com")
    org_b = create_org(client, user_b["access_token"], name="Tenant B")

    project_b = client.post(
        f"/api/v1/organizations/{org_b['id']}/projects",
        json={"name": "B's Secret Project"},
        headers=auth_headers(user_b["access_token"]),
    )
    assert project_b.status_code == 201
    project_b_id = project_b.json()["id"]

    # User A is not a member of org_b at all: direct org access is denied.
    cross_org_read = client.get(
        f"/api/v1/organizations/{org_b['id']}/projects/{project_b_id}", headers=auth_headers(user_a["access_token"])
    )
    assert cross_org_read.status_code == 403

    # Even scoped under A's own organization, B's project id must not resolve.
    scoped_under_a = client.get(
        f"/api/v1/organizations/{org_a['id']}/projects/{project_b_id}", headers=auth_headers(user_a["access_token"])
    )
    assert scoped_under_a.status_code == 404

    # And org A's project list must never include org B's project.
    org_a_projects = client.get(
        f"/api/v1/organizations/{org_a['id']}/projects", headers=auth_headers(user_a["access_token"])
    )
    assert all(p["id"] != project_b_id for p in org_a_projects.json())
