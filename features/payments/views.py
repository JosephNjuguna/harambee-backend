import json
import uuid

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from config.auth import current_user
from config.firebase import SERVER_TIMESTAMP, get_db
from features.payments.services import (
    handle_daraja_callback,
    normalize_ke_phone,
    query_stk_status,
    trigger_daraja_stk_push,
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

    # Same auth as the profile routes: identify the user from the Bearer token.
    user = current_user(request)
    if user is None:
        response = JsonResponse(
            {"detail": "Unauthorized: missing, invalid or expired token."}, status=401
        )
        response["WWW-Authenticate"] = 'Bearer realm="api"'
        return response
    if not user.get("name"):
        user["name"] = user["email"].split("@")[0]

    reference = f"pledge_{uuid.uuid4().hex[:12]}"
    print(
        f"[MPESA][PLEDGE_INITIATE] reference={reference} project_id={project_id} "
        f"phone={clean_phone} amount={numeric_amount}"
    )
    db = get_db()

    stk_result = trigger_daraja_stk_push(
        phone=clean_phone,
        amount_kes=numeric_amount,
        reference=reference,
        transaction_desc=f"Pledge {project_id}",
    )
    print(f"[MPESA][PLEDGE_STK_RESULT] reference={reference} stk_result={stk_result}")

    daraja_data = stk_result.get("daraja") or {}
    checkout_request_id = stk_result.get("checkout_request_id")

    db.collection("pledges").document(reference).set(
        {
            "project_id": project_id,
            "amount": numeric_amount,
            "phone": clean_phone,
            "name": user["name"],
            "email": user["email"],
            "status": "pending",
            "checkoutRequestId": checkout_request_id,
            "merchantRequestId": stk_result.get("merchant_request_id"),
            "createdAt": SERVER_TIMESTAMP,
        }
    )

    prompt_message = (
        daraja_data.get("CustomerMessage")
        or f"M-Pesa prompt sent to +{clean_phone}. Enter your PIN on your phone to complete KES {numeric_amount:,.0f}."
    )

    return JsonResponse(
        {
            "status": "pending",
            "reference": reference,
            "phone": clean_phone,
            "message": prompt_message,
            "mpesa_dispatched": stk_result.get("triggered", False),
            "reason": stk_result.get("reason"),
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
            "project_id": doc.get("project_id") or doc.get("projectId", ""),
            "amount": doc.get("amount", 0),
        },
        status=200,
    )


@require_GET
def pledge_query_view(request, reference):
    """
    Diagnostic endpoint: ask Safaricom directly what it thinks happened to
    this pledge's CheckoutRequestID, instead of only trusting the callback.
    Does not write anything - read-only, for debugging during dev.
    """
    clean_ref = (reference or "").strip()
    if not clean_ref:
        return JsonResponse({"error": "reference is required"}, status=400)

    db = get_db()
    snap = db.collection("pledges").document(clean_ref).get()
    if not snap.exists:
        return JsonResponse({"error": "Pledge not found"}, status=404)

    doc = snap.to_dict() or {}
    checkout_request_id = doc.get("checkoutRequestId")
    if not checkout_request_id:
        return JsonResponse({"error": "No checkoutRequestId stored for this pledge"}, status=400)

    result = query_stk_status(checkout_request_id)
    return JsonResponse(
        {
            "reference": clean_ref,
            "stored_status": doc.get("status"),
            "checkout_request_id": checkout_request_id,
            "daraja_query_result": result,
        },
        status=200,
    )


@csrf_exempt
@require_POST
def daraja_callback_view(request):
    payload = _parse_json_body(request)
    if payload is None:
        return JsonResponse({"error": "Invalid JSON payload"}, status=400)

    result, status_code = handle_daraja_callback(payload)
    return JsonResponse(result, status=status_code)