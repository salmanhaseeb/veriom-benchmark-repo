"""Domain-level enumerations shared across services, repositories, and models."""

from enum import Enum


class MembershipRole(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"


class ProjectStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class JobStatus(str, Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class WebhookEventType(str, Enum):
    DOCUMENT_PROCESSING_COMPLETED = "document.processing.completed"
    DOCUMENT_PROCESSING_FAILED = "document.processing.failed"


class WebhookDeliveryStatus(str, Enum):
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class AuditAction(str, Enum):
    USER_LOGIN = "user.login"
    USER_REGISTERED = "user.registered"
    ORGANIZATION_CREATED = "organization.created"
    MEMBERSHIP_INVITED = "membership.invited"
    MEMBERSHIP_ROLE_CHANGED = "membership.role_changed"
    MEMBERSHIP_REMOVED = "membership.removed"
    PROJECT_CREATED = "project.created"
    PROJECT_UPDATED = "project.updated"
    PROJECT_ARCHIVED = "project.archived"
    DOCUMENT_UPLOADED = "document.uploaded"
    API_KEY_CREATED = "api_key.created"
    API_KEY_REVOKED = "api_key.revoked"
    WEBHOOK_REGISTERED = "webhook.registered"
    WEBHOOK_DELETED = "webhook.deleted"


# Roles that are permitted to perform organization-owner-only actions.
OWNER_ONLY_ROLES = {MembershipRole.OWNER}
# Roles that are permitted to perform admin-or-above actions.
ADMIN_OR_ABOVE_ROLES = {MembershipRole.OWNER, MembershipRole.ADMIN}
