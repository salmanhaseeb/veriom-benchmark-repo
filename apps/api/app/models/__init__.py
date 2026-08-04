"""Import every model so they register on Base.metadata (used by Alembic and tests)."""

from app.models.api_key import ApiKey
from app.models.audit_log import AuditLog
from app.models.document import Document
from app.models.membership import Membership
from app.models.organization import Organization
from app.models.processing_job import ProcessingJob
from app.models.project import Project
from app.models.user import User
from app.models.webhook import WebhookDelivery, WebhookEndpoint

__all__ = [
    "ApiKey",
    "AuditLog",
    "Document",
    "Membership",
    "Organization",
    "ProcessingJob",
    "Project",
    "User",
    "WebhookDelivery",
    "WebhookEndpoint",
]
