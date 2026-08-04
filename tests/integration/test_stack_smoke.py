"""Smoke tests against a fully running stack (`docker compose up --build`).

These intentionally duplicate a little of what apps/api/tests already covers
in isolation, but here they run against the real Postgres/Redis/worker
containers rather than an in-memory SQLite fixture, catching integration
issues (wrong env var, migrations not applied, worker not connected, CORS
misconfigured) that per-app tests can't see.
"""
import requests


def test_health_endpoint_reports_healthy_stack(api_base_url: str) -> None:
    response = requests.get(f"{api_base_url}/health", timeout=10)
    assert response.status_code == 200
    body = response.json()
    assert body["database"]["status"] == "ok"
    assert body["redis"]["status"] == "ok"


def test_full_register_login_create_org_flow(api_base_url: str, registered_user: dict) -> None:
    headers = {"Authorization": f"Bearer {registered_user['access_token']}"}

    me = requests.get(f"{api_base_url}/auth/me", headers=headers, timeout=10)
    assert me.status_code == 200
    assert me.json()["email"] == registered_user["email"]

    created = requests.post(
        f"{api_base_url}/organizations", json={"name": "Integration Test Org"}, headers=headers, timeout=10
    )
    assert created.status_code == 201

    listed = requests.get(f"{api_base_url}/organizations", headers=headers, timeout=10)
    assert listed.status_code == 200
    assert any(org["id"] == created.json()["id"] for org in listed.json())
