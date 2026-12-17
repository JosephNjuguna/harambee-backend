import json
from functools import wraps

import jwt  # pip install PyJWT
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET

from .serializers import profile_response, project_summary, validate_project_payload
from .services import create_project, get_projects_created_by, get_projects_supported_by

def _unauthorized(message):
    response = JsonResponse({"detail": message}, status=401)
    response["WWW-Authenticate"] = 'Bearer realm="api"'
    return response


def get_current_user(request):
    """
    Reads 'Authorization: Bearer <jwt>', verifies signature and expiry,
    and returns ({"email", "name"}, None) or (None, error_message).
    """
    auth = request.headers.get("Authorization", "")
    parts = auth.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None, "Unauthorized: send 'Authorization: Bearer <token>'."

    try:
        payload = jwt.decode(
            parts[1],
            settings.JWT_SECRET,                 # or settings.SECRET_KEY
            algorithms=["HS256"],                # always pin the algorithm
            options={"require": ["exp", "email"]},
        )
    except jwt.ExpiredSignatureError:
        return None, "Token has expired."
    except jwt.InvalidTokenError:
        return None, "Invalid token."

    email = str(payload["email"]).strip().lower()
    if not email:
        return None, "Invalid token."
    name = str(payload.get("name", "")).strip() or email.split("@")[0]
    return {"email": email, "name": name}, None


def bearer_required(view):
    """Authenticates the request and passes `user` to the view as 2nd argument."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        user, error = get_current_user(request)
        if user is None:
            return _unauthorized(error)
        return view(request, user, *args, **kwargs)
    return wrapper


@require_GET
@bearer_required
def get_profile(request, user):
    projects = get_projects_created_by(user["email"])
    return JsonResponse(profile_response(user["name"], user["email"], projects), status=200)


@require_GET
@bearer_required
def get_pledged_projects(request, user):
    """GET /api/profile/pledges - projects the user pledged to (without any pledger data)."""
    projects = get_projects_supported_by(user["email"])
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

    clean, errors = validate_project_payload(data)  # validates before hitting the DB
    if errors:
        return JsonResponse({"detail": "Validation failed.", "errors": errors}, status=400)

    project = create_project(user, clean)
    return JsonResponse(project_summary(project), status=201)