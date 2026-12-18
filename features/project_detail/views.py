import json

from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from config.firebase import verify_request

from features.project_detail.services import (
    get_project,
    get_project_comments,
    create_project_comment,
    get_project_pledgers,
)


@require_http_methods(["GET"])
def project_detail_view(request, project_id):
    """GET /projects/{project_id}"""

    try:
        project = get_project(project_id)

        if project is None:
            return JsonResponse(
                {"error": "Project not found."},
                status=404,
            )

        return JsonResponse(project, status=200)

    except Exception:
        return JsonResponse(
            {"error": "Unable to retrieve project details."},
            status=500,
        )


@require_http_methods(["GET", "POST"])
def project_comments_view(request, project_id):
    """GET and POST /projects/{project_id}/comments"""

    if request.method == "GET":
        try:
            comments = get_project_comments(project_id)

            if comments is None:
                return JsonResponse(
                    {"error": "Project not found."},
                    status=404,
                )

            return JsonResponse(
                comments,
                safe=False,
                status=200,
            )

        except Exception:
            return JsonResponse(
                {"error": "Unable to retrieve project comments."},
                status=500,
            )

    # POST requires an authenticated Firebase user.
    user_claims = verify_request(request)

    if not user_claims:
        return JsonResponse(
            {"error": "Authentication required."},
            status=401,
        )

    try:
        body = json.loads(request.body or "{}")

    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"error": "Invalid JSON request body."},
            status=400,
        )

    if not isinstance(body, dict):
        return JsonResponse(
            {"error": "Request body must be a JSON object."},
            status=400,
        )

    text = body.get("text", "")

    if not isinstance(text, str) or not text.strip():
        return JsonResponse(
            {"error": "Comment text is required."},
            status=400,
        )

    text = text.strip()

    if len(text) > 2000:
        return JsonResponse(
            {"error": "Comment cannot exceed 2000 characters."},
            status=400,
        )

    try:
        comment = create_project_comment(
            project_id,
            user_claims,
            text,
        )

        if comment is None:
            return JsonResponse(
                {"error": "Project not found."},
                status=404,
            )

        return JsonResponse(
            comment,
            status=201,
        )

    except ValueError as error:
        return JsonResponse(
            {"error": str(error)},
            status=400,
        )

    except Exception:
        return JsonResponse(
            {"error": "Unable to create comment."},
            status=500,
        )


@require_http_methods(["GET"])
def project_pledgers_view(request, project_id):
    """GET /projects/{project_id}/pledgers - public list: name, amount, date."""

    try:
        pledgers = get_project_pledgers(project_id)

        if pledgers is None:
            return JsonResponse(
                {"error": "Project not found."},
                status=404,
            )

        return JsonResponse(
            {"count": len(pledgers), "pledgers": pledgers},
            status=200,
        )

    except Exception:
        return JsonResponse(
            {"error": "Unable to retrieve project pledgers."},
            status=500,
        )

