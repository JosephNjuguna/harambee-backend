from datetime import datetime, timezone
from uuid import uuid4

from google.cloud.firestore_v1 import ArrayUnion

from config.firebase import get_db

from features.project_detail.serializers import (
    serialize_project,
    serialize_comment,
    serialize_pledger,
)


def get_project(project_id):
    """Retrieve one project using its Firestore document ID."""

    db = get_db()

    project_ref = db.collection("projects").document(project_id)
    project_doc = project_ref.get()

    if not project_doc.exists:
        return None

    return serialize_project(
        project_doc.id,
        project_doc.to_dict() or {},
    )


def get_project_comments(project_id):
    """Retrieve comments from the project's comments array."""

    db = get_db()

    project_ref = db.collection("projects").document(project_id)
    project_doc = project_ref.get()

    if not project_doc.exists:
        return None

    project_data = project_doc.to_dict() or {}
    comments = project_data.get("comments", [])

    if not isinstance(comments, list):
        return []

    serialized_comments = []

    for index, comment in enumerate(comments):
        if not isinstance(comment, dict):
            continue

        comment_id = comment.get("id") or str(index)

        serialized_comments.append(
            serialize_comment(comment_id, comment)
        )

    return serialized_comments


def create_project_comment(project_id, user_claims, text):
    """Append a comment to the project's comments array."""

    db = get_db()

    project_ref = db.collection("projects").document(project_id)
    project_doc = project_ref.get()

    if not project_doc.exists:
        return None

    user_id = user_claims.get("uid")

    if not user_id:
        raise ValueError("Authenticated user ID is missing.")

    user_name = (
        user_claims.get("name")
        or user_claims.get("display_name")
        or user_claims.get("email")
        or "Community member"
    )

    comment_id = str(uuid4())

    comment_data = {
        "id": comment_id,
        "userId": user_id,
        "userName": user_name,
        "text": text,
        "createdAt": datetime.now(timezone.utc),
    }

    # Append the comment without replacing existing comments.
    project_ref.update({
        "comments": ArrayUnion([comment_data])
    })

    return serialize_comment(comment_id, comment_data)


def get_project_pledgers(project_id):
    """Retrieve the public pledger list (newest first) from the project's
    pledgers array. Returns None if the project does not exist."""

    db = get_db()

    project_doc = db.collection("projects").document(project_id).get()

    if not project_doc.exists:
        return None

    pledgers = (project_doc.to_dict() or {}).get("pledgers", [])

    if not isinstance(pledgers, list):
        return []

    serialized = [
        serialize_pledger(pledger)
        for pledger in pledgers
        if isinstance(pledger, dict)
    ]

    # ISO strings sort chronologically; entries without a date go last.
    serialized.sort(key=lambda item: item["pledgedAt"] or "", reverse=True)

    return serialized
