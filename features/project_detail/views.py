from fastapi import Request
from starlette.concurrency import run_in_threadpool

from config.auth import current_user
from config.http import InvalidJSON, json_response, read_json

from features.project_detail.services import (
    get_project,
    get_project_comments,
    create_project_comment,
    get_project_pledgers,
)


def project_detail_view(project_id: str):
    """GET /projects/{project_id}"""

    try:
        project = get_project(project_id)

        if project is None:
            return json_response({"error": "Project not found."}, status=404)

        return json_response(project, status=200)

    except Exception:
        return json_response(
            {"error": "Unable to retrieve project details."},
            status=500,
        )


def project_comments_list_view(project_id: str):
    """GET /projects/{project_id}/comments"""

    try:
        comments = get_project_comments(project_id)

        if comments is None:
            return json_response({"error": "Project not found."}, status=404)

        return json_response(comments, status=200)

    except Exception:
        return json_response(
            {"error": "Unable to retrieve project comments."},
            status=500,
        )


async def project_comment_create_view(project_id: str, request: Request):
    # Same bearer token as the profile and payments routes
    user = current_user(request)

    if user is None:
        return json_response({"error": "Authentication required."}, status=401)

    try:
        body = await read_json(request)
    except InvalidJSON:
        return json_response({"error": "Invalid JSON request body."}, status=400)

    if not isinstance(body, dict):
        return json_response(
            {"error": "Request body must be a JSON object."},
            status=400,
        )

    text = body.get("text", "")

    if not isinstance(text, str) or not text.strip():
        return json_response({"error": "Comment text is required."}, status=400)

    text = text.strip()

    if len(text) > 2000:
        return json_response(
            {"error": "Comment cannot exceed 2000 characters."},
            status=400,
        )

    try:
        comment = await run_in_threadpool(
            create_project_comment,
            project_id,
            user,
            text,
        )

        if comment is None:
            return json_response({"error": "Project not found."}, status=404)

        return json_response(comment, status=201)

    except ValueError as error:
        return json_response({"error": str(error)}, status=400)

    except Exception:
        return json_response({"error": "Unable to create comment."}, status=500)


def project_pledgers_view(project_id: str):
    """GET /projects/{project_id}/pledgers - public list: name, amount, date."""

    try:
        pledgers = get_project_pledgers(project_id)

        if pledgers is None:
            return json_response({"error": "Project not found."}, status=404)

        return json_response(
            {"count": len(pledgers), "pledgers": pledgers},
            status=200,
        )

    except Exception:
        return json_response(
            {"error": "Unable to retrieve project pledgers."},
            status=500,
        )
