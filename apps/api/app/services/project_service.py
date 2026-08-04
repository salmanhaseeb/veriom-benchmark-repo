from sqlalchemy.orm import Session

from app.domain.enums import AuditAction
from app.models.project import Project
from app.repositories.project_repository import ProjectRepository
from app.services.audit_service import AuditService
from app.services.authorization_service import AuthorizationService
from app.services.exceptions import NotFoundError


class ProjectService:
    def __init__(self, db: Session):
        self.db = db
        self.project_repo = ProjectRepository(db)
        self.authz = AuthorizationService(db)
        self.audit_service = AuditService(db)

    def _get_project_in_org(self, *, project_id: str, organization_id: str) -> Project:
        project = self.project_repo.get_by_id(project_id)
        if project is None or project.organization_id != organization_id:
            # Same NotFoundError whether the project doesn't exist at all, or
            # exists but belongs to a different organization: cross-tenant
            # access must never be distinguishable from "not found".
            raise NotFoundError("Project not found")
        return project

    def list_projects(self, *, user_id: str, organization_id: str) -> list[Project]:
        self.authz.require_membership(user_id=user_id, organization_id=organization_id)
        return self.project_repo.list_for_organization(organization_id)

    def get_project(self, *, user_id: str, organization_id: str, project_id: str) -> Project:
        self.authz.require_membership(user_id=user_id, organization_id=organization_id)
        return self._get_project_in_org(project_id=project_id, organization_id=organization_id)

    def create_project(self, *, user_id: str, organization_id: str, name: str, description: str | None) -> Project:
        self.authz.require_membership(user_id=user_id, organization_id=organization_id)
        project = self.project_repo.create(organization_id=organization_id, name=name, description=description)
        self.audit_service.record(
            organization_id=organization_id,
            actor_user_id=user_id,
            action=AuditAction.PROJECT_CREATED,
            metadata={"project_id": project.id, "name": name},
        )
        self.db.commit()
        return project

    def update_project(
        self,
        *,
        user_id: str,
        organization_id: str,
        project_id: str,
        name: str | None,
        description: str | None,
    ) -> Project:
        self.authz.require_membership(user_id=user_id, organization_id=organization_id)
        project = self._get_project_in_org(project_id=project_id, organization_id=organization_id)
        project = self.project_repo.update(project, name=name, description=description)
        self.audit_service.record(
            organization_id=organization_id,
            actor_user_id=user_id,
            action=AuditAction.PROJECT_UPDATED,
            metadata={"project_id": project.id},
        )
        self.db.commit()
        return project

    def archive_project(self, *, user_id: str, organization_id: str, project_id: str) -> Project:
        self.authz.require_admin_or_above(user_id=user_id, organization_id=organization_id)
        project = self._get_project_in_org(project_id=project_id, organization_id=organization_id)
        project = self.project_repo.archive(project)
        self.audit_service.record(
            organization_id=organization_id,
            actor_user_id=user_id,
            action=AuditAction.PROJECT_ARCHIVED,
            metadata={"project_id": project.id},
        )
        self.db.commit()
        return project
