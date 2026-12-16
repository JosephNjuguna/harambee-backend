# Add this feature's Django path(...) entries here.
from django.urls import path

from features.profile.views import create_project_view, get_pledged_projects, get_profile

# Mounted at /api/profile/ in routes/urls.py, so this is POST /api/profile/projects
# (both with and without the trailing slash work, so the frontend can use either).
urlpatterns = [
    path("/profile", get_profile, name="view-profile"),
    path("/pledges", get_pledged_projects, name="view-pledges"),
    path("/createproject", create_project_view, name="profile-create-project"),
]
