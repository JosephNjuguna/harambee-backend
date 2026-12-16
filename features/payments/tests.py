import hashlib
import hmac
import json
from unittest.mock import MagicMock, patch
from django.test import Client, TestCase, override_settings


class PaystackWebhookTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.url = "/api/payments/webhooks/paystack"
        self.secret = "sk_test_webhook_secret"

    def _sign(self, raw_bytes: bytes) -> str:
        return hmac.new(self.secret.encode("utf-8"), raw_bytes, hashlib.sha512).hexdigest()

    @override_settings()
    def test_rejects_invalid_signature_with_401(self):
        with patch.dict("os.environ", {"PAYSTACK_SECRET_KEY": self.secret}):
            body = json.dumps({"event": "charge.success", "data": {"reference": "HRB-1"}}).encode()
            res = self.client.post(
                self.url,
                data=body,
                content_type="application/json",
                HTTP_X_PAYSTACK_SIGNATURE="bad_sig",
            )
        self.assertEqual(res.status_code, 401)

    @patch("features.payments.services.get_db")
    def test_charge_success_updates_pledge_and_project_once(self, mock_get_db):
        mock_db = MagicMock()
        mock_get_db.return_value = mock_db
        mock_tx = MagicMock()
        mock_db.transaction.return_value = mock_tx

        pledge_snap = MagicMock()
        pledge_snap.exists = True
        pledge_snap.to_dict.return_value = {"status": "pending", "projectId": "proj-1", "amount": 500}

        project_snap = MagicMock()
        project_snap.exists = True

        pledge_ref = MagicMock()
        pledge_ref.get.return_value = pledge_snap
        project_ref = MagicMock()
        project_ref.get.return_value = project_snap

        def doc_side_effect(doc_id):
            return pledge_ref if doc_id == "HRB-1" else project_ref

        mock_db.collection.return_value.document.side_effect = doc_side_effect

        payload = {"event": "charge.success", "data": {"reference": "HRB-1", "amount": 50000}}
        raw = json.dumps(payload).encode()
        with patch.dict("os.environ", {"PAYSTACK_SECRET_KEY": self.secret}):
            res = self.client.post(
                self.url,
                data=raw,
                content_type="application/json",
                HTTP_X_PAYSTACK_SIGNATURE=self._sign(raw),
            )

        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "updated")
        self.assertEqual(mock_tx.update.call_count, 2)

    @patch("features.payments.services.get_db")
    def test_duplicate_charge_success_is_ignored(self, mock_get_db):
        mock_db = MagicMock()
        mock_get_db.return_value = mock_db
        mock_tx = MagicMock()
        mock_db.transaction.return_value = mock_tx

        pledge_snap = MagicMock()
        pledge_snap.exists = True
        pledge_snap.to_dict.return_value = {"status": "success", "projectId": "proj-1", "amount": 500}

        pledge_ref = MagicMock()
        pledge_ref.get.return_value = pledge_snap
        mock_db.collection.return_value.document.return_value = pledge_ref

        payload = {"event": "charge.success", "data": {"reference": "HRB-1", "amount": 50000}}
        raw = json.dumps(payload).encode()
        with patch.dict("os.environ", {"PAYSTACK_SECRET_KEY": self.secret}):
            res = self.client.post(
                self.url,
                data=raw,
                content_type="application/json",
                HTTP_X_PAYSTACK_SIGNATURE=self._sign(raw),
            )

        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "duplicate")
        mock_tx.update.assert_not_called()

    @patch("features.payments.services.get_db")
    def test_failed_charge_marks_pledge_failed(self, mock_get_db):
        mock_db = MagicMock()
        mock_get_db.return_value = mock_db

        pledge_snap = MagicMock()
        pledge_snap.exists = True
        pledge_snap.to_dict.return_value = {"status": "pending", "projectId": "proj-1", "amount": 500}

        pledge_ref = MagicMock()
        pledge_ref.get.return_value = pledge_snap
        mock_db.collection.return_value.document.return_value = pledge_ref

        payload = {"event": "charge.failed", "data": {"reference": "HRB-2"}}
        raw = json.dumps(payload).encode()
        with patch.dict("os.environ", {"PAYSTACK_SECRET_KEY": self.secret}):
            res = self.client.post(
                self.url,
                data=raw,
                content_type="application/json",
                HTTP_X_PAYSTACK_SIGNATURE=self._sign(raw),
            )

        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "failed")
        pledge_ref.update.assert_called_once_with({"status": "failed"})