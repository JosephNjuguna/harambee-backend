import json

from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET

from .serializers import profile_response, project_summary, validate_project_payload
from .services import create_project, get_projects_created_by, get_projects_supported_by

def get_current_user(request):
    # function that will check the bearer token
    email = request.headers.get("X-User-Email", "").strip().lower()
    if not email:
        return None
    name = request.headers.get("X-User-Name", "").strip() or email.split("@")[0]
    return {"email": email, "name": name}

@require_GET
def get_profile(request):
    user = get_current_user(request)
    if user is None:
        return JsonResponse({"detail": "Unauthorized: send the X-User-Email header."}, status=401)
    projects = get_projects_created_by(user["email"])
    return JsonResponse(profile_response(user["name"], user["email"], projects), status=200)

@require_GET
def get_pledged_projects(request):
    """GET /api/profile/pledges - projects the user pledged to (without any pledger data)."""
    user = get_current_user(request)
    if user is None:
        return JsonResponse({"detail": "Unauthorized: send the X-User-Email header."}, status=401)

    projects = get_projects_supported_by(user["email"])
    return JsonResponse({
        "name":user["name"],
        "email": user["email"],
        "projectsCount": len(projects),
        "projects": [project_summary(p) for p in projects],
    }, status=200)

@require_POST
def create_project_view(request):
    # POST /api/profile/createproject - create a project. Returns 201 with the project.
    user = get_current_user(request)
    if user is None:
        return JsonResponse({"detail": "Unauthorized: send the X-User-Email header."}, status=401)

    try:
        data = json.loads(request.body or b"")
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"detail": "Request body must be valid JSON."}, status=400)

    clean, errors = validate_project_payload(data)# it validate that the data is correct b4 sending to db,if any errors they are sent back.
    if errors:
        return JsonResponse({"detail": "Validation failed.", "errors": errors}, status=400)

    project = create_project(user, clean)
    return JsonResponse(project_summary(project), status=201)
