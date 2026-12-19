from fastapi import APIRouter

from features.api_docs import views

# Your hand-written docs (docs/api/openapi.yaml). FastAPI's own auto docs are at /docs and /redoc.
router = APIRouter(include_in_schema=False)

router.add_api_route("/", views.swagger_ui, methods=["GET"])
router.add_api_route("/openapi.yaml", views.openapi_spec, methods=["GET"])
router.add_api_route("/swagger/", views.swagger_ui, methods=["GET"])
router.add_api_route("/swagger/openapi.yaml", views.openapi_spec, methods=["GET"])
