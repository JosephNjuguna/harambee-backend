import json
from unittest.mock import patch, MagicMock

from django.test import TestCase
from django.urls import reverse


class InitiatePledgeEndpointTests(TestCase):
    def setUp(self):
        self.url = reverse("initiate_pledge")
        self.auth = {"HTTP_AUTHORIZATION": "Bearer valid-token"}

    def _post(self, payload, **extra):
        return self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type="application/json",
            **extra,
        )

    def test_requires_authentication(self):
        res = self._post({"projectId": "proj-1", "amount": 1000})
        self.assertEqual(res.status_code, 401)

    @patch("features.payments.services.requests.post")
    @patch("features.payments.services.get_db")
    @patch("features.payments.views.verify_request")
    def test_initiates_pledge_successfully(self, mock_verify, mock_get_db, mock_post):
        mock_verify.return_value = {"uid": "user-1"}
        pledge_doc = mock_get_db.return_value.collection.return_value.document.return_value
        project_doc = MagicMock()
        project_doc.exists = True
        project_doc.to_dict.return_value = {"status": "active"}
        mock_get_db.return_value.collection.return_value.document.return_value.get.return_value = project_doc
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"status": True}
        mock_post.return_value = mock_resp

        res = self._post(
            {"projectId": "proj-1", "amount": 1000, "phone": "+254712345678"},
            **self.auth,
        )

        self.assertEqual(res.status_code, 202, res.content.decode())
        data = res.json()
        self.assertEqual(data["status"], "pending")
        self.assertTrue(data["reference"].startswith("HRB-"))

        pledge_doc.set.assert_called_once()
        saved = pledge_doc.set.call_args[0][0]
        self.assertEqual(saved["phone"], "+254712345678")
        self.assertEqual(saved["amount"], 1000)
        self.assertEqual(saved["status"], "pending")
        self.assertEqual(mock_post.call_args[1]["json"]["amount"], 100000)

    @patch("features.payments.views.verify_request")
    def test_rejects_invalid_amount(self, mock_verify):
        mock_verify.return_value = {"uid": "user-1"}

        res = self._post(
            {"projectId": "proj-1", "amount": -5, "phone": "+254712345678"},
            **self.auth,
        )

        self.assertEqual(res.status_code, 400)