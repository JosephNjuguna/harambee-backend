import logging

from fastapi import Depends, Request
from starlette.concurrency import run_in_threadpool

from config.auth import require_user
from config.http import InvalidJSON, json_response, read_json

from .serializers import profile_response, project_summary, validate_project_payload
from .services import (
    DuplicateProjectError,
    create_project,
    get_projects_created_by,
    get_projects_supported_by,
)

logger = logging.getLogger(__name__)


def get_profile(user: dict = Depends(require_user)):
    """GET /api/profile/profile - the signed-in user and the projects they created."""
    try:
        projects = get_projects_created_by(user["email"])
    except Exception:
        logger.exception("get_profile failed")
        return json_response({"detail": "Something went wrong."}, status=500)
    return json_response(profile_response(user["name"], user["email"], projects), status=200)


def get_pledged_projects(user: dict = Depends(require_user)):
    """GET /api/profile/pledges - projects the user pledged to (without any pledger data)."""
    try:
        projects = get_projects_supported_by(user["email"])
    except Exception:
        logger.exception("get_pledged_projects failed")
        return json_response({"detail": "Something went wrong."}, status=500)
    return json_response({
        "name": user["name"],
        "email": user["email"],
        "projectsCount": len(projects),
        "projects": [project_summary(p) for p in projects],
    }, status=200)


async def create_project_view(request: Request, user: dict = Depends(require_user)):
    """POST /api/profile/createproject - create a project. Returns 201 with the project."""
    try:
        data = await read_json(request, empty=b"")
    except InvalidJSON:
        return json_response({"detail": "Request body must be valid JSON."}, status=400)

    clean, errors = validate_project_payload(data)
    if errors:
        return json_response({"detail": "Validation failed.", "errors": errors}, status=400)

    try:
        project = await run_in_threadpool(create_project, user, clean)
    except DuplicateProjectError as exc:
        return json_response(
            {"detail": exc.message, "errors": {"name": exc.message}}, status=409
        )
    except Exception:
        logger.exception("create_project failed")
        return json_response({"detail": "Something went wrong."}, status=500)
    return json_response(project_summary(project), status=201)
