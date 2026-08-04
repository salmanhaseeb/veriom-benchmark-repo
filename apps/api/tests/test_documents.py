import io

import pytest
from fastapi.testclient import TestClient

from tests.conftest import auth_headers, register_and_login


def setup_project(client: TestClient) -> dict:
    owner = register_and_login(client, email="doc-owner@example.com")
    org = client.post(
        "/api/v1/organizations", json={"name": "Doc Org"}, headers=auth_headers(owner["access_token"])
    ).json()
    project = client.post(
        f"/api/v1/organizations/{org['id']}/projects",
        json={"name": "Doc Project"},
        headers=auth_headers(owner["access_token"]),
    ).json()
    return {"owner": owner, "org": org, "project": project}


def _upload_url(ctx: dict) -> str:
    return f"/api/v1/organizations/{ctx['org']['id']}/projects/{ctx['project']['id']}/documents"


def test_upload_document_succeeds_and_creates_processing_job(client: TestClient, fake_task_queue) -> None:
    ctx = setup_project(client)
    response = client.post(
        _upload_url(ctx),
        files={"file": ("notes.txt", io.BytesIO(b"hello world"), "text/plain")},
        headers=auth_headers(ctx["owner"]["access_token"]),
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["document"]["original_filename"] == "notes.txt"
    assert body["processing_job"]["status"] == "queued"
    assert len(fake_task_queue.enqueued) == 1
    assert fake_task_queue.enqueued[0]["document_id"] == body["document"]["id"]


def test_upload_rejects_disallowed_content_type(client: TestClient) -> None:
    ctx = setup_project(client)
    response = client.post(
        _upload_url(ctx),
        files={"file": ("script.exe", io.BytesIO(b"MZ..."), "application/x-msdownload")},
        headers=auth_headers(ctx["owner"]["access_token"]),
    )
    assert response.status_code == 422


def test_upload_rejects_oversized_file(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    import app.api.routes.documents as documents_route
    import app.services.document_service as document_service_module

    monkeypatch.setattr(documents_route.settings, "MAX_UPLOAD_SIZE_BYTES", 10)
    monkeypatch.setattr(document_service_module.settings, "MAX_UPLOAD_SIZE_BYTES", 10)

    ctx = setup_project(client)
    response = client.post(
        _upload_url(ctx),
        files={"file": ("big.txt", io.BytesIO(b"x" * 1000), "text/plain")},
        headers=auth_headers(ctx["owner"]["access_token"]),
    )
    assert response.status_code == 413


def test_upload_rejects_empty_file(client: TestClient) -> None:
    ctx = setup_project(client)
    response = client.post(
        _upload_url(ctx),
        files={"file": ("empty.txt", io.BytesIO(b""), "text/plain")},
        headers=auth_headers(ctx["owner"]["access_token"]),
    )
    assert response.status_code == 422


def test_non_member_cannot_upload_document(client: TestClient) -> None:
    ctx = setup_project(client)
    outsider = register_and_login(client, email="doc-outsider@example.com")
    response = client.post(
        _upload_url(ctx),
        files={"file": ("notes.txt", io.BytesIO(b"hello"), "text/plain")},
        headers=auth_headers(outsider["access_token"]),
    )
    assert response.status_code == 403


def test_list_documents_returns_uploaded_files(client: TestClient) -> None:
    ctx = setup_project(client)
    client.post(
        _upload_url(ctx),
        files={"file": ("a.txt", io.BytesIO(b"content a"), "text/plain")},
        headers=auth_headers(ctx["owner"]["access_token"]),
    )
    response = client.get(_upload_url(ctx), headers=auth_headers(ctx["owner"]["access_token"]))
    assert response.status_code == 200
    assert len(response.json()) == 1
