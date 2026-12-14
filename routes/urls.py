from django.urls import include, path
urlpatterns=[
    path("auth/", include("routes.auth_routes")),
    path("projects/", include("routes.projects_routes")),
    path("project-detail/", include("routes.project_detail_routes")),
    path("profile/", include("routes.profile_routes")),
    path("payments/", include("routes.payments_routes")),
]
