import hashlib
import hmac
import os
from google.cloud import firestore
from config.firebase import SERVER_TIMESTAMP, get_db


def verify_paystack_signature(raw_body: bytes, signature: str | None) -> bool:
    secret = os.getenv("PAYSTACK_SECRET_KEY", "")
    if not secret or not signature:
        return False
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha512).hexdigest()
    return hmac.compare_digest(expected, signature)


@firestore.transactional
def _apply_charge_success(transaction, pledge_ref, db, amount_fallback):
    pledge_snap = pledge_ref.get(transaction=transaction)
    if not pledge_snap.exists:
        return "ignored"

    pledge_data = pledge_snap.to_dict() or {}
    if pledge_data.get("status") == "success":
        return "duplicate"

    project_id = pledge_data.get("project_id")
    amount = pledge_data.get("amount", amount_fallback)
    project_ref = db.collection("projects").document(project_id) if project_id else None
    project_snap = project_ref.get(transaction=transaction) if project_ref else None

    transaction.update(pledge_ref, {"status": "success", "paidAt": SERVER_TIMESTAMP})
    if project_ref and project_snap and project_snap.exists:
        transaction.update(
            project_ref,
            {
                "amountRaised": firestore.Increment(amount),
                "backersCount": firestore.Increment(1),
            },
        )
    return "updated"


def handle_paystack_webhook(payload: dict) -> dict:
    event = payload.get("event")
    data = payload.get("data") or {}
    reference = data.get("reference")
    if not reference:
        return {"status": "ignored", "reason": "missing_reference"}

    db = get_db()
    pledge_ref = db.collection("pledges").document(reference)

    if event == "charge.success":
        amount_naira_or_kes = (data.get("amount") or 0) / 100
        tx = db.transaction()
        outcome = _apply_charge_success(tx, pledge_ref, db, amount_naira_or_kes)
        return {"status": outcome, "reference": reference}

    if event in {"charge.failed", "paymentrequest.pending.failed"}:
        snap = pledge_ref.get()
        if snap.exists and (snap.to_dict() or {}).get("status") != "success":
            pledge_ref.update({"status": "failed"})
            return {"status": "failed", "reference": reference}
        return {"status": "ignored", "reference": reference}

    return {"status": "ignored", "event": event}