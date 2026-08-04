from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate
from app.services.project_service import ProjectService

router = APIRouter(prefix="/organizations/{organization_id}/projects", tags=["projects"])


@router.get("", response_model=list[ProjectRead])
def list_projects(organization_id: str, user: CurrentUser, db: DbSession) -> list[ProjectRead]:
    projects = ProjectService(db).list_projects(user_id=user.id, organization_id=organization_id)
    return [ProjectRead.model_validate(p) for p in projects]


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(organization_id: str, payload: ProjectCreate, user: CurrentUser, db: DbSession) -> ProjectRead:
    project = ProjectService(db).create_project(
        user_id=user.id, organization_id=organization_id, name=payload.name, description=payload.description
    )
    return ProjectRead.model_validate(project)


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(organization_id: str, project_id: str, user: CurrentUser, db: DbSession) -> ProjectRead:
    project = ProjectService(db).get_project(user_id=user.id, organization_id=organization_id, project_id=project_id)
    return ProjectRead.model_validate(project)


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project(
    organization_id: str, project_id: str, payload: ProjectUpdate, user: CurrentUser, db: DbSession
) -> ProjectRead:
    project = ProjectService(db).update_project(
        user_id=user.id,
        organization_id=organization_id,
        project_id=project_id,
        name=payload.name,
        description=payload.description,
    )
    return ProjectRead.model_validate(project)


@router.post("/{project_id}/archive", response_model=ProjectRead)
def archive_project(organization_id: str, project_id: str, user: CurrentUser, db: DbSession) -> ProjectRead:
    project = ProjectService(db).archive_project(
        user_id=user.id, organization_id=organization_id, project_id=project_id
    )
    return ProjectRead.model_validate(project)
