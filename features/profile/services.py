# Firebase is configured once in config/firebase.py - import from there, never initialise it here.
import hashlib
import secrets
from datetime import datetime, timezone

from google.api_core.exceptions import AlreadyExists
from google.cloud.firestore_v1.base_query import FieldFilter

from config.firebase import get_db

PROJECTS_COLLECTION = "projects"
FINGERPRINTS_COLLECTION = "project_fingerprints"

DUPLICATE_MESSAGES = {
    "name": "You already have a project with this name.",
    "clone": "A project with the same name, description and goal already exists.",
}


class DuplicateProjectError(Exception):
    """Raised when a project is a duplicate. `field` is the error key shown to the client."""

    def __init__(self, field):
        self.field = field
        self.message = DUPLICATE_MESSAGES[field]
        super().__init__(self.message)


def _norm(text):
    # Ignore case and extra spaces, so "Water  Project" and "water project" count as the same.
    return " ".join(str(text or "").split()).casefold()


def _hash(*parts):
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


def get_projects_created_by(email):
    # All projects whose creatorId (the creator's email) matches `email`, newest first.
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

def create_project(user, clean):
    # Save a new project. Its id is 6 random digits and is also the Firestore document id.
    # Duplicates are blocked two ways:
    #   1. Same creator + same name (compared without case/extra spaces) -> "name"
    #   2. Anyone + same name + description + goalAmount (a clone)        -> "clone"
    # Rule 1 is first checked against existing projects (covers projects made before this check
    # existed). Both rules are then locked with fingerprint documents that are created in the same
    # batch as the project, so a double click / two requests at once cannot both succeed.
    db = get_db()

    wanted = _norm(clean["name"])
    for existing in get_projects_created_by(user["email"]):
        if _norm(existing.get("name")) == wanted:
            raise DuplicateProjectError("name")

    fingerprints = {
        "name": db.collection(FINGERPRINTS_COLLECTION).document(
            _hash("owner-name", user["email"].strip().lower(), wanted)
        ),
        "clone": db.collection(FINGERPRINTS_COLLECTION).document(
            _hash("content", wanted, _norm(clean["description"]), str(clean["goalAmount"]))
        ),
    }

    now = datetime.now(timezone.utc)
    for _ in range(10):
        project_id = str(secrets.randbelow(900000) + 100000)
        doc = {
            "projectId": project_id,
            "name": clean["name"],
            "description": clean["description"],
            "goalAmount": clean["goalAmount"],
            "deadline": clean["deadline"],
            "imageUrl": clean["imageUrl"],
            "creatorId": user["email"],
            "creatorName": user["name"],
            "amountRaised": 0,
            "backersCount": 0,
            "status": "active",
            "createdAt": now,
            "comments": [],
            "pledgers": [],
        }
        batch = db.batch()
        # .create() fails if the document already exists, and then nothing in the batch is saved
        batch.create(db.collection(PROJECTS_COLLECTION).document(project_id), doc)
        for ref in fingerprints.values():
            batch.create(ref, {"projectId": project_id, "createdAt": now})
        try:
            batch.commit()
        except AlreadyExists:
            # Either a fingerprint exists (duplicate) or the random project id was taken (retry)
            for field, ref in fingerprints.items():
                if ref.get().exists:
                    raise DuplicateProjectError(field)
            continue
        doc["id"] = project_id
        return doc
    raise RuntimeError("Could not generate a unique project id")
