import os

os.environ.setdefault("SECRET_KEY", "test-secret-key-do-not-use-in-production")
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")

import shutil
import tempfile
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db, get_storage_dep, get_task_queue_dep, get_webhook_sender_dep
from app.db.base import Base
from app.infrastructure.storage import LocalFileStorage
from app.infrastructure.task_queue import TaskQueuePort
from app.infrastructure.webhook_client import WebhookDeliveryResult, WebhookSenderPort
from app.main import app


class FakeTaskQueue(TaskQueuePort):
    def __init__(self) -> None:
        self.enqueued: list[dict] = []

    def enqueue_document_processing(self, *, document_id: str, job_id: str) -> str:
        self.enqueued.append({"document_id": document_id, "job_id": job_id})
        return "fake-task-id"


class FakeWebhookSender(WebhookSenderPort):
    def __init__(self, *, succeed: bool = True) -> None:
        self.succeed = succeed
        self.calls: list[dict] = []

    def send(self, *, url: str, secret: str, payload: str, timeout_seconds: float) -> WebhookDeliveryResult:
        self.calls.append({"url": url, "payload": payload})
        if self.succeed:
            return WebhookDeliveryResult(success=True, status_code=200, error=None)
        return WebhookDeliveryResult(success=False, status_code=None, error="connection refused")


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture()
def storage_dir() -> Generator[str, None, None]:
    path = tempfile.mkdtemp(prefix="veriom-test-uploads-")
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


@pytest.fixture()
def fake_task_queue() -> FakeTaskQueue:
    return FakeTaskQueue()


@pytest.fixture()
def fake_webhook_sender() -> FakeWebhookSender:
    return FakeWebhookSender()


@pytest.fixture()
def client(
    db_session: Session, storage_dir: str, fake_task_queue: FakeTaskQueue, fake_webhook_sender: FakeWebhookSender
) -> Generator[TestClient, None, None]:
    def _get_db_override() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _get_db_override
    app.dependency_overrides[get_storage_dep] = lambda: LocalFileStorage(storage_dir)
    app.dependency_overrides[get_task_queue_dep] = lambda: fake_task_queue
    app.dependency_overrides[get_webhook_sender_dep] = lambda: fake_webhook_sender

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def register_and_login(
    client: TestClient, *, email: str, password: str = "correct-horse-battery-9", full_name: str = "Test User"
) -> dict:
    register_response = client.post(
        "/api/v1/auth/register", json={"email": email, "password": password, "full_name": full_name}
    )
    assert register_response.status_code == 201, register_response.text

    login_response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login_response.status_code == 200, login_response.text
    tokens = login_response.json()
    return {"user": register_response.json(), "access_token": tokens["access_token"]}


def auth_headers(access_token: str) -> dict:
    return {"Authorization": f"Bearer {access_token}"}
