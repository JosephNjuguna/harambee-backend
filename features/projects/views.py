import logging

from config.http import json_response

from .services import get_projects
from .serializers import serialize_projects

logger = logging.getLogger(__name__)

def projects_list():
    """Public endpoint for retrieving projects."""

    try:
        projects = get_projects()

        data = serialize_projects(projects)

        return json_response(data, status=200)

    except Exception:
        logger.exception("Failed to retrieve projects")
        return json_response(
            {"error": "Unable to retrieve projects."},
            status=500,
        )