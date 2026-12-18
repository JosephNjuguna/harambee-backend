
from datetime import datetime, timezone
from uuid import uuid4

from google.cloud.firestore_v1 import ArrayUnion

from config.firebase import get_db

from features.project_detail.serializers import (
    serialize_project,
    serialize_comment,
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
    """Save a comment to Firestore and return the saved comment."""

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

    project_ref.update({
        "comments": ArrayUnion([comment_data])
    })

    # IMPORTANT: Return the comment after saving it.
    return serialize_comment(comment_id, comment_data)
