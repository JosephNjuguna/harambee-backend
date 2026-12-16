import json

from datetime import date, timedelta
from unittest.mock import patch

from django.test import SimpleTestCase, RequestFactory

from features.project_detail.serializers import (
    format_date,
    calculate_days_left,
    serialize_project,
    serialize_comment,
    serialize_update,
)

from features.project_detail import views


class ProjectSerializerTests(SimpleTestCase):

    def test_format_date_with_none(self):
        self.assertEqual(format_date(None), "")

    def test_format_date_with_date(self):
        value = date(2026, 12, 16)
        self.assertEqual(format_date(value), "16 Dec 2026")

    def test_calculate_days_left(self):
        deadline = date.today() + timedelta(days=5)
        self.assertEqual(calculate_days_left(deadline), 5)

    def test_calculate_days_left_for_past_deadline(self):
        deadline = date.today() - timedelta(days=2)
        self.assertEqual(calculate_days_left(deadline), 0)

    def test_serialize_project_uses_actual_firestore_fields(self):
        data = {
            "name": "Community Water Project",
            "creatorName": "John",
            "creatorId": "user-123",
            "amountRaised": 150000,
            "goalAmount": 500000,
            "backersCount": 25,
            "status": "Active",
            "description": "Water project",
            "imageUrl": "https://example.com/image.jpg",
        }

        result = serialize_project("project-123", data)

        self.assertEqual(result["id"], "project-123")
        self.assertEqual(result["name"], "Community Water Project")
        self.assertEqual(result["creator"], "John")
        self.assertEqual(result["creatorId"], "user-123")
        self.assertEqual(result["amountRaised"], 150000)
        self.assertEqual(result["goalAmount"], 500000)
        self.assertEqual(result["backers"], 25)

    def test_serialize_project_handles_missing_fields(self):
        result = serialize_project("project-123", {})

        self.assertEqual(result["id"], "project-123")
        self.assertEqual(result["name"], "")
        self.assertEqual(result["amountRaised"], 0)
        self.assertEqual(result["goalAmount"], 0)
        self.assertEqual(result["backers"], 0)

    def test_serialize_comment_uses_firestore_field_names(self):
        data = {
            "userId": "user-123",
            "userName": "Jane",
            "text": "Great project!",
        }

        result = serialize_comment("comment-123", data)

        self.assertEqual(result["id"], "comment-123")
        self.assertEqual(result["name"], "Jane")
        self.assertEqual(result["message"], "Great project!")


class ProjectDetailViewTests(SimpleTestCase):

    def setUp(self):
        self.factory = RequestFactory()

    @patch("features.project_detail.views.get_project")
    def test_get_project_success(self, mock_get_project):
        mock_get_project.return_value = {
            "id": "project-123",
            "name": "Water Project",
        }

        request = self.factory.get("/projects/project-123")

        response = views.project_detail_view(
            request,
            "project-123",
        )

        self.assertEqual(response.status_code, 200)

        result = json.loads(response.content)

        self.assertEqual(result["id"], "project-123")
        self.assertEqual(result["name"], "Water Project")

    @patch("features.project_detail.views.get_project")
    def test_get_project_not_found(self, mock_get_project):
        mock_get_project.return_value = None

        request = self.factory.get("/projects/project-123")

        response = views.project_detail_view(
            request,
            "project-123",
        )

        self.assertEqual(response.status_code, 404)

    @patch("features.project_detail.views.get_project")
    def test_get_project_server_error(self, mock_get_project):
        mock_get_project.side_effect = Exception("Firestore error")

        request = self.factory.get("/projects/project-123")

        response = views.project_detail_view(
            request,
            "project-123",
        )

        self.assertEqual(response.status_code, 500)

    @patch("features.project_detail.views.get_project_comments")
    def test_get_comments_success(self, mock_comments):
        mock_comments.return_value = [
            {
                "id": "comment-1",
                "name": "Jane",
                "message": "Great project!",
            }
        ]

        request = self.factory.get(
            "/projects/project-123/comments"
        )

        response = views.project_comments_view(
            request,
            "project-123",
        )

        self.assertEqual(response.status_code, 200)

        result = json.loads(response.content)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "Jane")

    @patch("features.project_detail.views.get_project_comments")
    def test_get_comments_project_not_found(self, mock_comments):
        mock_comments.return_value = None

        request = self.factory.get(
            "/projects/project-123/comments"
        )

        response = views.project_comments_view(
            request,
            "project-123",
        )

        self.assertEqual(response.status_code, 404)

    @patch("features.project_detail.views.get_project_comments")
    def test_get_comments_server_error(self, mock_comments):
        mock_comments.side_effect = Exception("Firestore error")

        request = self.factory.get(
            "/projects/project-123/comments"
        )

        response = views.project_comments_view(
            request,
            "project-123",
        )

        self.assertEqual(response.status_code, 500)

    @patch("features.project_detail.views.verify_request")
    def test_post_comment_requires_authentication(self, mock_auth):
        mock_auth.return_value = None

        request = self.factory.post(
            "/projects/project-123/comments",
            data=json.dumps({"text": "Hello"}),
            content_type="application/json",
        )

        response = views.project_comments_view(
            request,
            "project-123",
        )

        self.assertEqual(response.status_code, 401)

    @patch("features.project_detail.views.verify_request")
    def test_post_comment_rejects_invalid_json(self, mock_auth):
        mock_auth.return_value = {"uid": "user-123"}

        request = self.factory.post(
            "/projects/project-123/comments",
            data="{invalid-json",
            content_type="application/json",
        )

        response = views.project_comments_view(
            request,
            "project-123",
        )

        self.assertEqual(response.status_code, 400)

    @patch("features.project_detail.views.verify_request")
    def test_post_comment_rejects_empty_text(self, mock_auth):
        mock_auth.return_value = {"uid": "user-123"}

        request = self.factory.post(
            "/projects/project-123/comments",
            data=json.dumps({"text": "   "}),
            content_type="application/json",
        )

        response = views.project_comments_view(
            request,
            "project-123",
        )

        self.assertEqual(response.status_code, 400)

    @patch("features.project_detail.views.verify_request")
    def test_post_comment_rejects_long_text(self, mock_auth):
        mock_auth.return_value = {"uid": "user-123"}

        request = self.factory.post(
            "/projects/project-123/comments",
            data=json.dumps({"text": "a" * 2001}),
            content_type="application/json",
        )

        response = views.project_comments_view(
            request,
            "project-123",
        )

        self.assertEqual(response.status_code, 400)

    @patch("features.project_detail.views.create_project_comment")
    @patch("features.project_detail.views.verify_request")
    def test_post_comment_success(self, mock_auth, mock_create):
        mock_auth.return_value = {
            "uid": "user-123",
            "name": "Jane",
        }

        mock_create.return_value = {
            "id": "comment-123",
            "name": "Jane",
            "date": "16 Dec 2026",
            "message": "Great project!",
        }

        request = self.factory.post(
            "/projects/project-123/comments",
            data=json.dumps({"text": "Great project!"}),
            content_type="application/json",
        )

        response = views.project_comments_view(
            request,
            "project-123",
        )

        self.assertEqual(response.status_code, 201)

        result = json.loads(response.content)

        self.assertEqual(result["message"], "Great project!")

        mock_create.assert_called_once_with(
            "project-123",
            mock_auth.return_value,
            "Great project!",
        )

    @patch("features.project_detail.views.create_project_comment")
    @patch("features.project_detail.views.verify_request")
    def test_post_comment_project_not_found(self, mock_auth, mock_create):
        mock_auth.return_value = {"uid": "user-123"}
        mock_create.return_value = None

        request = self.factory.post(
            "/projects/project-123/comments",
            data=json.dumps({"text": "Hello"}),
            content_type="application/json",
        )

        response = views.project_comments_view(
            request,
            "project-123",
        )

        self.assertEqual(response.status_code, 404)

    @patch("features.project_detail.views.get_project_updates")
    def test_get_updates_success(self, mock_updates):
        mock_updates.return_value = [
            {
                "id": "update-1",
                "title": "Progress report",
                "message": "Work has started.",
            }
        ]

        request = self.factory.get(
            "/projects/project-123/updates"
        )

        response = views.project_updates_view(
            request,
            "project-123",
        )

        self.assertEqual(response.status_code, 200)

        result = json.loads(response.content)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], "Progress report")

    @patch("features.project_detail.views.get_project_updates")
    def test_get_updates_project_not_found(self, mock_updates):
        mock_updates.return_value = None

        request = self.factory.get(
            "/projects/project-123/updates"
        )

        response = views.project_updates_view(
            request,
            "project-123",
        )

        self.assertEqual(response.status_code, 404)

    @patch("features.project_detail.views.get_project_updates")
    def test_get_updates_server_error(self, mock_updates):
        mock_updates.side_effect = Exception("Firestore error")

        request = self.factory.get(
            "/projects/project-123/updates"
        )

        response = views.project_updates_view(
            request,
            "project-123",
        )

        self.assertEqual(response.status_code, 500)