from fastapi import APIRouter

from features.project_detail import views

router = APIRouter(tags=["Project detail"])

router.add_api_route("/projects/{project_id}",views.project_detail_view,methods=["GET"],summary="Get one project",)
router.add_api_route("/projects/{project_id}/comments",views.project_comments_list_view,methods=["GET"],summary="List a project's comments",)
router.add_api_route("/projects/{project_id}/comments",views.project_comment_create_view,methods=["POST"],status_code=201,summary="Add a comment (sign-in required)",)
router.add_api_route("/projects/{project_id}/pledgers",views.project_pledgers_view,methods=["GET"],summary="List a project's pledgers (name, amount, date)",)