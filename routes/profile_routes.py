from fastapi import APIRouter

from features.profile.views import create_project_view, get_pledged_projects, get_profile

router = APIRouter(tags=["Profile"])
router.add_api_route("/profile",get_profile,methods=["GET"],summary="Signed-in user and their projects")
router.add_api_route("/pledges",get_pledged_projects,methods=["GET"],summary="Projects the user pledged to")
router.add_api_route("/createproject",create_project_view,methods=["POST"],status_code=201,summary="Create a project",)
