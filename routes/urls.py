from django.urls import include, path
urlpatterns=[
    path("api/auth/", include("routes.auth_routes")),
    path("api/projects/", include("routes.projects_routes")),
    path("api/project-detail/", include("routes.project_detail_routes")),
    path("api/profile/", include("routes.profile_routes")),
    # path("api/payments/", include("routes.payments_routes")),
]
from django.urls import include, path

urlpatterns = [
    path("", include("routes.payments_routes")),
]