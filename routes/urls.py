
from django.urls import include, path


urlpatterns = [
    # Authentication
    path("api/auth/", include("routes.auth_routes")),

    # Projects
    path("api/projects/", include("routes.projects_routes")),

    # Project details, comments and pledgers
    path("api/project-detail/", include("routes.project_detail_routes")),

    # User profiles and project creation
    path("api/profile/", include("routes.profile_routes")),

    # Payments and M-Pesa
    path("api/payments/", include("routes.payments_routes")),

    # Swagger API Documentation
    path("swagger/", include("routes.api_docs_routes")),
    path("", include("routes.api_docs_routes")),
]
