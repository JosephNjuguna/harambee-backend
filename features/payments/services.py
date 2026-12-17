from config.firebase import get_db, get_auth, get_bucket, verify_id_token, SERVER_TIMESTAMP
import os
import re
import uuid
from datetime import datetime, timezone

import requests

from config.firebase import SERVER_TIMESTAMP, get_db

PAYSTACK_CHARGE_URL = "https://api.paystack.co/charge"


class PaymentValidationError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def normalize_kenyan_phone(phone):
    if not isinstance(phone, str):
        raise PaymentValidationError("phone must be a string.")
    digits = re.sub(r"\D", "", phone.strip())
    if digits.startswith("254") and len(digits) == 12:
        local = digits[3:]
    elif digits.startswith("0") and len(digits) == 10:
        local = digits[1:]
    elif len(digits) == 9:
        local = digits
    else:
        raise PaymentValidationError("Invalid Kenyan phone number format.")

    if not local.startswith("7") or len(local) != 9:
        raise PaymentValidationError("Phone must normalize to +2547XXXXXXXX.")
    return f"+254{local}"


def validate_amount(amount):
    if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
        raise PaymentValidationError("amount must be a positive integer in KES.")
    return amount


def _is_deadline_passed(deadline):
    if deadline is None:
        return False
    now = datetime.now(timezone.utc)
    if hasattr(deadline, "timestamp"):
        return datetime.fromtimestamp(deadline.timestamp(), tz=timezone.utc) <= now
    if isinstance(deadline, datetime):
        dt = deadline if deadline.tzinfo else deadline.replace(tzinfo=timezone.utc)
        return dt <= now
    if isinstance(deadline, str):
        parsed = datetime.fromisoformat(deadline.replace("Z", "+00:00"))
        dt = parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
        return dt <= now
    return False


def initiate_pledge_payment(user_claims, payload):
    if not isinstance(payload, dict):
        raise PaymentValidationError("Request body must be valid JSON.")

    project_id = str(payload.get("projectId") or "").strip()
    if not project_id:
        raise PaymentValidationError("projectId is required.")

    amount = validate_amount(payload.get("amount"))
    phone = normalize_kenyan_phone(payload.get("phone"))

    db = get_db()
    project_snap = db.collection("projects").document(project_id).get()
    if not project_snap.exists:
        raise PaymentValidationError("Project not found.", status_code=404)

    project_data = project_snap.to_dict() or {}
    if project_data.get("status") != "active":
        raise PaymentValidationError("Project is not active.")
    if _is_deadline_passed(project_data.get("deadline")):
        raise PaymentValidationError("Project deadline has passed.")

    secret_key = os.getenv("PAYSTACK_SECRET_KEY", "").strip()
    if not secret_key:
        raise PaymentValidationError("Paystack secret key is not configured.", status_code=500)

    user_id = user_claims.get("uid") or user_claims.get("user_id")
    pledge_doc_ref = db.collection("pledges").document()
    reference = f"HRB-{uuid.uuid4().hex[:12].upper()}"

    pledge_doc_ref.set({
        "id": pledge_doc_ref.id,
        "projectId": project_id,
        "userId": user_id,
        "amount": amount,
        "phone": phone,
        "reference": reference,
        "status": "pending",
        "createdAt": SERVER_TIMESTAMP,
    })

    email = user_claims.get("email") or f"{user_id}@harambee.local"
    paystack_payload = {
        "email": email,
        "amount": amount * 100,
        "currency": "KES",
        "reference": reference,
        "mobile_money": {
            "phone": phone,
            "provider": "mpesa",
        },
    }

    try:
        resp = requests.post(
            PAYSTACK_CHARGE_URL,
            json=paystack_payload,
            headers={
                "Authorization": f"Bearer {secret_key}",
                "Content-Type": "application/json",
            },
            timeout=15,
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        raise PaymentValidationError(f"Failed to initiate Paystack charge: {exc}", status_code=502) from exc

    return {"reference": reference, "status": "pending"}