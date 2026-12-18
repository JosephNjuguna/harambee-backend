from django.urls import path

from features.project_detail import views


urlpatterns = [
    path(
        "projects/<str:project_id>",
        views.project_detail_view,
        name="project-detail",
    ),

    path(
        "projects/<str:project_id>/comments",
        views.project_comments_view,
        name="project-comments",
    ),

    path(
        "projects/<str:project_id>/pledgers",
        views.project_pledgers_view,
        name="project-pledgers",
    ),
]