from fastapi.testclient import TestClient


def test_health_endpoint_reports_component_status(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["database"]["status"] == "ok"
    assert "redis" in body
    assert "worker" in body
    assert body["status"] in ("ok", "degraded")


def test_health_endpoint_does_not_require_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code != 401
