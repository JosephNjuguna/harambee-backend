import uuid

from fastapi import Request
from starlette.concurrency import run_in_threadpool

from config.auth import current_user, unauthorized_response
from config.firebase import SERVER_TIMESTAMP, get_db
from config.http import InvalidJSON, json_response, read_json
from features.payments.services import (
    handle_daraja_callback,
    normalize_ke_phone,
    query_stk_status,
    trigger_daraja_stk_push,
)


def _start_pledge(user, project_id, clean_phone, numeric_amount):
    """Blocking part of a pledge: call Daraja, then save the pending pledge."""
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

    return {
        "status": "pending",
        "reference": reference,
        "phone": clean_phone,
        "message": prompt_message,
        "mpesa_dispatched": stk_result.get("triggered", False),
        "reason": stk_result.get("reason"),
    }


async def pledge_initiate_view(request: Request):
    try:
        data = await read_json(request)
    except InvalidJSON:
        return json_response({"error": "Invalid JSON body"}, status=400)
    if not isinstance(data, dict):
        return json_response({"error": "Invalid JSON body"}, status=400)

    project_id = str(data.get("project_id") or data.get("projectId") or "").strip()
    raw_phone = str(data.get("phone") or "").strip()
    raw_amount = data.get("amount")

    try:
        numeric_amount = float(raw_amount)
    except (TypeError, ValueError):
        numeric_amount = 0.0

    if not project_id:
        return json_response({"error": "project_id is required"}, status=400)
    if numeric_amount <= 0:
        return json_response({"error": "amount must be greater than 0"}, status=400)

    clean_phone = normalize_ke_phone(raw_phone)
    if not clean_phone:
        return json_response({"error": "phone is required"}, status=400)

    # Same auth as the profile routes: identify the user from the Bearer token.
    user = current_user(request)
    if user is None:
        return unauthorized_response()
    if not user.get("name"):
        user["name"] = user["email"].split("@")[0]

    result = await run_in_threadpool(_start_pledge, user, project_id, clean_phone, numeric_amount)
    return json_response(result, status=201)


def pledge_status_view(reference: str):
    clean_ref = (reference or "").strip()
    if not clean_ref:
        return json_response({"error": "reference is required"}, status=400)

    db = get_db()
    snap = db.collection("pledges").document(clean_ref).get()
    if not snap.exists:
        return json_response({"error": "Pledge not found"}, status=404)

    doc = snap.to_dict() or {}
    return json_response(
        {
            "reference": clean_ref,
            "status": doc.get("status", "pending"),
            "project_id": doc.get("project_id") or doc.get("projectId", ""),
            "amount": doc.get("amount", 0),
        },
        status=200,
    )


def pledge_query_view(reference: str):
    """
    Diagnostic endpoint: ask Safaricom directly what it thinks happened to
    this pledge's CheckoutRequestID, instead of only trusting the callback.
    Does not write anything - read-only, for debugging during dev.
    """
    clean_ref = (reference or "").strip()
    if not clean_ref:
        return json_response({"error": "reference is required"}, status=400)

    db = get_db()
    snap = db.collection("pledges").document(clean_ref).get()
    if not snap.exists:
        return json_response({"error": "Pledge not found"}, status=404)

    doc = snap.to_dict() or {}
    checkout_request_id = doc.get("checkoutRequestId")
    if not checkout_request_id:
        return json_response(
            {"error": "No checkoutRequestId stored for this pledge"}, status=400
        )

    result = query_stk_status(checkout_request_id)
    return json_response(
        {
            "reference": clean_ref,
            "stored_status": doc.get("status"),
            "checkout_request_id": checkout_request_id,
            "daraja_query_result": result,
        },
        status=200,
    )


async def daraja_callback_view(request: Request):
    try:
        payload = await read_json(request)
    except InvalidJSON:
        return json_response({"error": "Invalid JSON payload"}, status=400)
    if not isinstance(payload, dict):
        return json_response({"error": "Invalid JSON payload"}, status=400)

    result, status_code = await run_in_threadpool(handle_daraja_callback, payload)
    return json_response(result, status=status_code)
