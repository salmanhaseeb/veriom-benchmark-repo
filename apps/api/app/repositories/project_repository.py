from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.enums import ProjectStatus
from app.models.project import Project


class ProjectRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, project_id: str) -> Project | None:
        return self.db.get(Project, project_id)

    def list_for_organization(self, organization_id: str) -> list[Project]:
        stmt = select(Project).where(Project.organization_id == organization_id)
        return list(self.db.execute(stmt).scalars().all())

    def create(self, *, organization_id: str, name: str, description: str | None) -> Project:
        project = Project(organization_id=organization_id, name=name, description=description)
        self.db.add(project)
        self.db.flush()
        return project

    def update(self, project: Project, *, name: str | None, description: str | None) -> Project:
        if name is not None:
            project.name = name
        if description is not None:
            project.description = description
        self.db.flush()
        return project

    def archive(self, project: Project) -> Project:
        project.status = ProjectStatus.ARCHIVED
        self.db.flush()
        return project
