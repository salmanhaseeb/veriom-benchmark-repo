import tempfile

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.domain.enums import JobStatus, MembershipRole
from app.infrastructure.storage import LocalFileStorage
from app.infrastructure.webhook_client import WebhookDeliveryResult
from app.models.membership import Membership
from app.models.organization import Organization
from app.models.project import Project
from app.models.user import User
from app.repositories.document_repository import DocumentRepository, ProcessingJobRepository
from app.repositories.webhook_repository import WebhookEndpointRepository


@pytest.fixture()
def worker_env(monkeypatch: pytest.MonkeyPatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    TestSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    import app.worker.tasks as tasks_module

    monkeypatch.setattr(tasks_module, "SessionLocal", TestSessionLocal)

    storage_dir = tempfile.mkdtemp(prefix="veriom-worker-test-")
    storage = LocalFileStorage(storage_dir)
    monkeypatch.setattr(tasks_module, "get_storage", lambda: storage)

    class RecordingWebhookSender:
        def __init__(self) -> None:
            self.calls: list[dict] = []

        def send(self, *, url, secret, payload, timeout_seconds):
            self.calls.append({"url": url, "payload": payload})
            return WebhookDeliveryResult(success=True, status_code=200, error=None)

    sender = RecordingWebhookSender()
    monkeypatch.setattr(tasks_module, "get_webhook_sender", lambda: sender)

    session = TestSessionLocal()
    org = Organization(name="Worker Org", slug="worker-org")
    user = User(email="worker@example.com", password_hash="x", full_name="Worker User")
    session.add_all([org, user])
    session.flush()
    session.add(Membership(user_id=user.id, organization_id=org.id, role=MembershipRole.OWNER))
    project = Project(organization_id=org.id, name="Worker Project")
    session.add(project)
    session.flush()

    storage_key = "worker-org/doc.txt"
    storage.save(key=storage_key, content=b"document body")
    document = DocumentRepository(session).create(
        project_id=project.id,
        uploaded_by_user_id=user.id,
        original_filename="doc.txt",
        content_type="text/plain",
        size_bytes=13,
        storage_key=storage_key,
    )
    job = ProcessingJobRepository(session).create(document_id=document.id)
    session.commit()

    yield {
        "tasks_module": tasks_module,
        "session": session,
        "org": org,
        "document": document,
        "job": job,
        "sender": sender,
    }
    session.close()
    engine.dispose()


def test_process_document_marks_job_completed(worker_env) -> None:
    tasks_module = worker_env["tasks_module"]
    tasks_module.process_document.apply(args=[worker_env["document"].id, worker_env["job"].id])

    session = worker_env["session"]
    session.expire_all()  # the task committed via its own Session; refresh ours
    refreshed_job = ProcessingJobRepository(session).get_by_id(worker_env["job"].id)
    assert refreshed_job.status == JobStatus.COMPLETED
    assert refreshed_job.attempts == 1


def test_process_document_sends_webhook_on_completion(worker_env) -> None:
    tasks_module = worker_env["tasks_module"]
    session = worker_env["session"]
    WebhookEndpointRepository(session).create(
        organization_id=worker_env["org"].id, url="https://example.com/hook", secret="s3cr3t"
    )
    session.commit()

    tasks_module.process_document.apply(args=[worker_env["document"].id, worker_env["job"].id])
    session.expire_all()

    assert len(worker_env["sender"].calls) == 1
    assert worker_env["sender"].calls[0]["url"] == "https://example.com/hook"
    assert "document.processing.completed" in worker_env["sender"].calls[0]["payload"]


def test_process_document_marks_job_failed_when_file_missing(worker_env) -> None:
    tasks_module = worker_env["tasks_module"]
    session = worker_env["session"]

    document_repo = DocumentRepository(session)
    missing_document = document_repo.create(
        project_id=worker_env["document"].project_id,
        uploaded_by_user_id=worker_env["document"].uploaded_by_user_id,
        original_filename="missing.txt",
        content_type="text/plain",
        size_bytes=1,
        storage_key="does/not/exist.txt",
    )
    job_repo = ProcessingJobRepository(session)
    job = job_repo.create(document_id=missing_document.id)
    session.commit()

    tasks_module.process_document.apply(args=[missing_document.id, job.id])
    session.expire_all()

    refreshed_job = job_repo.get_by_id(job.id)
    assert refreshed_job.status == JobStatus.FAILED
    assert refreshed_job.error_message
