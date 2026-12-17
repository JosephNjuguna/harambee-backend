import hashlib
import hmac
import json
import os
import urllib.error
import urllib.request
from google.cloud import firestore
from config.firebase import SERVER_TIMESTAMP, get_db


def normalize_ke_phone(phone: str) -> str:
    digits = "".join(ch for ch in (phone or "") if ch.isdigit())
    if digits.startswith("0") and len(digits) == 10:
        return "254" + digits[1:]
    if digits.startswith("254") and len(digits) == 12:
        return digits
    return digits


def trigger_paystack_mpesa_charge(
    *,
    phone: str,
    amount_kes: float,
    reference: str,
    email: str = "supporter@harambee.local",
) -> dict:
    secret = os.getenv("PAYSTACK_SECRET_KEY", "").strip()
    if not secret:
        return {"triggered": False, "reason": "missing_secret_key"}

    formatted_phone = normalize_ke_phone(phone)
    payload = {
        "email": email,
        "amount": int(round(amount_kes * 100)),
        "currency": "KES",
        "reference": reference,
        "mobile_money": {
            "phone": formatted_phone,
            "provider": "mpesa",
        },
    }

    req = urllib.request.Request(
        "https://api.paystack.co/charge",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {secret}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return {"triggered": True, "paystack": data.get("data", {})}
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="ignore")
        return {"triggered": False, "reason": f"http_{err.code}", "detail": detail}
    except Exception as exc:
        return {"triggered": False, "reason": str(exc)}


def verify_paystack_signature(raw_body: bytes, signature: str | None) -> bool:
    secret = os.getenv("PAYSTACK_SECRET_KEY", "").strip()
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

    project_id = pledge_data.get("project id") or pledge_data.get("project_id")
    amount = pledge_data.get("amount", amount_fallback)
    project_ref = db.collection("projects").document(project_id) if project_id else None
    project_snap = project_ref.get(transaction=transaction) if project_ref else None

    transaction.update(
        pledge_ref,
        {
            "status": "success",
            "paidAt": SERVER_TIMESTAMP,
        },
    )

    if project_ref and project_snap and project_snap.exists:
        transaction.update(
            project_ref,
            {
                "amountRaised": firestore.Increment(amount),
                "backersCount": firestore.Increment(1),
            },
        )

    return "updated"


def handle_paystack_webhook(payload: dict) -> tuple[dict, int]:
    event = payload.get("event")
    data = payload.get("data") or {}
    reference = (data.get("reference") or "").strip()

    if not reference:
        return {"error": "missing reference"}, 400

    db = get_db()
    pledge_ref = db.collection("pledges").document(reference)

    if event == "charge.success":
        raw_amount = data.get("amount")
        amount_fallback = float(raw_amount) / 100 if isinstance(raw_amount, (int, float)) else 0
        outcome = _apply_charge_success(db.transaction(), pledge_ref, db, amount_fallback)
        return {"status": "ok", "outcome": outcome, "reference": reference}, 200

    if event in {"charge.failed", "transfer.failed"}:
        snap = pledge_ref.get()
        if snap.exists and (snap.to_dict() or {}).get("status") != "success":
            pledge_ref.update({"status": "failed"})
        return {"status": "ok", "outcome": "failed", "reference": reference}, 200

    return {"status": "ignored", "event": event}, 200