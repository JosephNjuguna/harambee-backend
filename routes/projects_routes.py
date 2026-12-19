from fastapi import APIRouter

from features.projects.views import projects_list

router = APIRouter(tags=["Projects"])
router.add_api_route("/projects", projects_list, methods=["GET"], summary="List all projects")
