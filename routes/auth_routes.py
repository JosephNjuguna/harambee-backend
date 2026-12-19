from fastapi import APIRouter

from features.auth import views

router = APIRouter(tags=["Auth"])

router.add_api_route("/signup", views.signup, methods=["POST"], status_code=201, summary="Create an account")
router.add_api_route("/login", views.login, methods=["POST"], summary="Log in and get a bearer token")
