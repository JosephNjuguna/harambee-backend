import logging

from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .services import get_projects
from .serializers import serialize_projects

logger = logging.getLogger(__name__)

@require_GET
def projects_list(request):
    """Public endpoint for retrieving projects."""

    try:
        projects = get_projects()

        data = serialize_projects(projects)

        return JsonResponse(
            data,
            safe=False,
            status=200,
        )

    except Exception:
        logger.exception("Failed to retrieve projects")

        return JsonResponse(
            {"error": "Unable to retrieve projects."},
            status=500,
        )