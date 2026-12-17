import json
import uuid
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST
from config.firebase import SERVER_TIMESTAMP, get_db
from features.payments.services import (
    handle_paystack_webhook,
    normalize_ke_phone,
    trigger_paystack_mpesa_charge,
    verify_paystack_signature,
)


def _parse_json_body(request):
    try:
        return json.loads((request.body or b"{}").decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


@csrf_exempt
@require_POST
def pledge_initiate_view(request):
    data = _parse_json_body(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)

    project_id = str(data.get("project_id") or data.get("projectId") or "").strip()
    raw_phone = str(data.get("phone") or "").strip()
    raw_amount = data.get("amount")

    try:
        numeric_amount = float(raw_amount)
    except (TypeError, ValueError):
        numeric_amount = 0.0

    if not project_id:
        return JsonResponse({"error": "project_id is required"}, status=400)
    if numeric_amount <= 0:
        return JsonResponse({"error": "amount must be greater than 0"}, status=400)

    clean_phone = normalize_ke_phone(raw_phone)
    if not clean_phone:
        return JsonResponse({"error": "phone is required"}, status=400)

    reference = f"pledge_{uuid.uuid4().hex[:12]}"
    db = get_db()

    db.collection("pledges").document(reference).set(
        {
            "project id": project_id,
            "amount": numeric_amount,
            "phone": clean_phone,
            "status": "pending",
            "createdAt": SERVER_TIMESTAMP,
        }
    )

    mpesa_result = trigger_paystack_mpesa_charge(
        phone=clean_phone,
        amount_kes=numeric_amount,
        reference=reference,
        email=str(data.get("email") or "supporter@harambee.local").strip(),
    )
    paystack_data = mpesa_result.get("paystack") or {}
    prompt_message = (
        paystack_data.get("display_text")
        or f"M-Pesa prompt sent to +{clean_phone}. Enter your PIN on your phone to complete KES {numeric_amount:,.0f}."
    )

    return JsonResponse(
        {
            "status": "pending",
            "reference": reference,
            "phone": clean_phone,
            "message": prompt_message,
            "mpesa_dispatched": mpesa_result.get("triggered", False),
        },
        status=201,
    )


@require_GET
def pledge_status_view(request, reference):
    clean_ref = (reference or "").strip()
    if not clean_ref:
        return JsonResponse({"error": "reference is required"}, status=400)

    db = get_db()
    snap = db.collection("pledges").document(clean_ref).get()
    if not snap.exists:
        return JsonResponse({"error": "Pledge not found"}, status=404)

    doc = snap.to_dict() or {}
    return JsonResponse(
        {
            "reference": clean_ref,
            "status": doc.get("status", "pending"),
            "project_id": doc.get("project id") or doc.get("project_id", ""),
            "amount": doc.get("amount", 0),
        },
        status=200,
    )


@csrf_exempt
@require_POST
def paystack_webhook_view(request):
    signature = request.headers.get("x-paystack-signature")
    if not verify_paystack_signature(request.body, signature):
        return JsonResponse({"error": "Invalid Paystack signature"}, status=401)

    payload = _parse_json_body(request)
    if payload is None:
        return JsonResponse({"error": "Invalid JSON payload"}, status=400)

    result, status_code = handle_paystack_webhook(payload)
    return JsonResponse(result, status=status_code)