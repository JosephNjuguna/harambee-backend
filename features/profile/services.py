# Firebase is configured once in config/firebase.py - import from there, never initialise it here.
from google.cloud.firestore_v1.base_query import FieldFilter

from config.firebase import get_db

PROJECTS_COLLECTION = "projects"


def get_projects_created_by(email):
    """All projects whose creatorId (the creator's email) matches `email`, newest first."""
    query = get_db().collection(PROJECTS_COLLECTION).where(
        filter=FieldFilter("creatorId", "==", email.strip().lower())
    )
    projects = []
    for snap in query.stream():
        data = snap.to_dict()
        data["id"] = snap.id
        projects.append(data)
    # Sorted here instead of with order_by, so Firestore needs no composite index.
    projects.sort(key=lambda p: p.get("createdAt") or 0, reverse=True)
    return projects


def get_projects_supported_by(email):
    # The pledgers array is removed from every project here, so other people's phone numbers arent shown,
    email = email.strip().lower()
    projects = []
    for snap in get_db().collection(PROJECTS_COLLECTION).stream():
        data = snap.to_dict()
        pledgers = data.pop("pledgers", None) or []  # pop = take it out of the result
        if any((p.get("email") or "").strip().lower() == email for p in pledgers):
            data["id"] = snap.id
            data["pledgersCount"] = len(pledgers)
            projects.append(data)
    projects.sort(key=lambda p: p.get("createdAt") or 0, reverse=True)
    return projects