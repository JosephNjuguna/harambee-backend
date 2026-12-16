import json

from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET


@require_GET
def get_profile(request):
    # get all projects by the user
    # we use their email to get the projects
    # we get their name and email  
    return JsonResponse({"detail": "profile good."}, status=200)

@require_GET
def get_pledged_projects(request):
    # get projects where the user pleadged
    # we achieve this by using their email
    return JsonResponse({"detail": "pledges good."}, status=200)


@require_POST
def create_project_view(request):
    return JsonResponse({"detail": "create pledges good."}, status=200)
