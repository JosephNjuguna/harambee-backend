from django.urls import path

from features.projects.views import projects_list

urlpatterns = [
    path("projects", projects_list, name="projects-list"),
]
