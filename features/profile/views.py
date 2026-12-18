import json
import logging
from functools import wraps

from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from config.auth import current_user

from .serializers import profile_response, project_summary, validate_project_payload
from .services import (
    DuplicateProjectError,
    create_project,
    get_projects_created_by,
    get_projects_supported_by,
)

logger = logging.getLogger(__name__)


def bearer_required(view):
    """Authenticates via config.auth.current_user and passes `user` as the 2nd argument."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        user = current_user(request)
        if user is None:
            response = JsonResponse(
                {"detail": "Unauthorized: missing, invalid or expired token."}, status=401
            )
            response["WWW-Authenticate"] = 'Bearer realm="api"'
            return response
        if not user.get("name"):
            user["name"] = user["email"].split("@")[0]
        return view(request, user, *args, **kwargs)
    return wrapper


@require_GET
@bearer_required
def get_profile(request, user):
    try:
        projects = get_projects_created_by(user["email"])
    except Exception:
        logger.exception("get_profile failed")
        return JsonResponse({"detail": "Something went wrong."}, status=500)
    return JsonResponse(profile_response(user["name"], user["email"], projects), status=200)


@require_GET
@bearer_required
def get_pledged_projects(request, user):
    """GET /api/profile/pledges - projects the user pledged to (without any pledger data)."""
    try:
        projects = get_projects_supported_by(user["email"])
    except Exception:
        logger.exception("get_pledged_projects failed")
        return JsonResponse({"detail": "Something went wrong."}, status=500)
    return JsonResponse({
        "name": user["name"],
        "email": user["email"],
        "projectsCount": len(projects),
        "projects": [project_summary(p) for p in projects],
    }, status=200)


@require_POST
@bearer_required
def create_project_view(request, user):
    """POST /api/profile/createproject - create a project. Returns 201 with the project."""
    try:
        data = json.loads(request.body or b"")
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"detail": "Request body must be valid JSON."}, status=400)

    clean, errors = validate_project_payload(data)
    if errors:
        return JsonResponse({"detail": "Validation failed.", "errors": errors}, status=400)

    try:
        project = create_project(user, clean)
    except DuplicateProjectError as exc:
        return JsonResponse(
            {"detail": exc.message, "errors": {"name": exc.message}}, status=409
        )
    except Exception:
        logger.exception("create_project failed")
        return JsonResponse({"detail": "Something went wrong."}, status=500)
    return JsonResponse(project_summary(project), status=201)