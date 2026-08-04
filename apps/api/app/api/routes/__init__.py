from fastapi import APIRouter

from app.api.routes import admin, api_keys, audit_logs, auth, documents, health, organizations, projects, webhooks

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(organizations.router)
api_router.include_router(projects.router)
api_router.include_router(documents.router)
api_router.include_router(api_keys.router)
api_router.include_router(webhooks.router)
api_router.include_router(audit_logs.router)
api_router.include_router(admin.router)
