import json

from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET

from .serializers import profile_response
from .services import get_projects_created_by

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
    # get projects where the user pleadged
    # we achieve this by using their email
    return JsonResponse({"detail": "pledges good."}, status=200)

@require_POST
def create_project_view(request):
    return JsonResponse({"detail": "create pledges good."}, status=200)
