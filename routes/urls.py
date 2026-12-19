from fastapi import FastAPI

from routes.api_docs_routes import router as api_docs_router
from routes.auth_routes import router as auth_router
from routes.payments_routes import router as payments_router
from routes.profile_routes import router as profile_router
from routes.project_detail_routes import router as project_detail_router
from routes.projects_routes import router as projects_router


def register_routes(app: FastAPI) -> None:
    # Authentication
    app.include_router(auth_router, prefix="/api/auth")

    # Projects
    app.include_router(projects_router, prefix="/api/projects")

    # Project details, comments and pledgers
    app.include_router(project_detail_router, prefix="/api/project-detail")

    # User profiles and project creation
    app.include_router(profile_router, prefix="/api/profile")

    # Payments and M-Pesa
    app.include_router(payments_router, prefix="/api/payments")

    # Your OpenAPI docs page (/ and /swagger/)
    app.include_router(api_docs_router)
