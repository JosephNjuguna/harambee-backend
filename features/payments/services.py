import base64
from datetime import datetime, timezone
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


def _daraja_base_url() -> str:
    env = os.getenv("MPESA_ENV", "sandbox").strip().lower()
    if env in ("production", "prod", "live"):
        return "https://api.safaricom.co.ke"
    return "https://sandbox.safaricom.co.ke"


def _get_daraja_access_token() -> tuple[str | None, str | None]:
    consumer_key = os.getenv("MPESA_CONSUMER_KEY", "").strip()
    consumer_secret = os.getenv("MPESA_CONSUMER_SECRET", "").strip()
    if not consumer_key or not consumer_secret:
        return None, "missing MPESA_CONSUMER_KEY or MPESA_CONSUMER_SECRET"

    raw_creds = f"{consumer_key}:{consumer_secret}".encode("utf-8")
    basic_auth = base64.b64encode(raw_creds).decode("utf-8")
    url = f"{_daraja_base_url()}/oauth/v1/generate?grant_type=client_credentials"

    req = urllib.request.Request(
        url,
        headers={"Authorization": f"Basic {basic_auth}"},
        method="GET",
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            token = (data.get("access_token") or "").strip()
            if not token:
                return None, "empty access_token in Daraja response"
            return token, None
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="ignore")
        print(f"[MPESA][OAUTH_HTTP_ERROR] status={err.code} body={detail}")
        return None, f"oauth http {err.code}: {detail}"
    except Exception as exc:
        print(f"[MPESA][OAUTH_EXCEPTION] {exc!r}")
        return None, str(exc)


def trigger_daraja_stk_push(
    *,
    phone: str,
    amount_kes: float,
    reference: str,
    transaction_desc: str | None = None,
) -> dict:
    shortcode = os.getenv("MPESA_SHORTCODE", "").strip()
    passkey = os.getenv("MPESA_PASSKEY", "").strip()
    callback_url = os.getenv("MPESA_CALLBACK_URL", "").strip()

    if not shortcode or not passkey or not callback_url:
        return {
            "triggered": False,
            "reason": "missing MPESA_SHORTCODE, MPESA_PASSKEY, or MPESA_CALLBACK_URL",
        }

    formatted_phone = normalize_ke_phone(phone)
    if not formatted_phone.startswith("254") or len(formatted_phone) != 12:
        return {
            "triggered": False,
            "reason": "invalid Kenyan phone number; expected 254XXXXXXXXX",
        }

    token, token_err = _get_daraja_access_token()
    if not token:
        return {"triggered": False, "reason": token_err}

    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    password = base64.b64encode(
        f"{shortcode}{passkey}{timestamp}".encode("utf-8")
    ).decode("utf-8")

    # AccountReference: strictly alphanumeric, max 12 chars (strip "_" etc.
    # from the raw reference rather than naively truncating it).
    account_reference = "".join(ch for ch in reference if ch.isalnum())[:12]

    payload = {
        "BusinessShortCode": shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": max(1, int(round(float(amount_kes)))),
        "PartyA": formatted_phone,
        "PartyB": shortcode,
        "PhoneNumber": formatted_phone,
        "CallBackURL": callback_url,
        "AccountReference": account_reference,
        "TransactionDesc": (transaction_desc or reference)[:13],
    }

    url = f"{_daraja_base_url()}/mpesa/stkpush/v1/processrequest"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    print(
        f"[MPESA][STK_REQUEST] phone={formatted_phone} amount={payload['Amount']} "
        f"reference={reference} shortcode={shortcode} env={_daraja_base_url()}"
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"[MPESA][STK_RESPONSE] {data}")
            response_code = str(data.get("ResponseCode", ""))
            if response_code == "0":
                print(
                    f"[MPESA][STK_ACCEPTED] checkout_request_id={data.get('CheckoutRequestID')} "
                    f"merchant_request_id={data.get('MerchantRequestID')}"
                )
                return {
                    "triggered": True,
                    "daraja": data,
                    "checkout_request_id": data.get("CheckoutRequestID"),
                    "merchant_request_id": data.get("MerchantRequestID"),
                }
            print(f"[MPESA][STK_REJECTED] {data.get('ResponseDescription')}")
            return {
                "triggered": False,
                "reason": data.get("ResponseDescription") or "Daraja STK push rejected",
                "daraja": data,
            }
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="ignore")
        print(f"[MPESA][STK_HTTP_ERROR] status={err.code} body={detail}")
        return {"triggered": False, "reason": f"stk http {err.code}: {detail}"}
    except Exception as exc:
        print(f"[MPESA][STK_EXCEPTION] {exc!r}")
        return {"triggered": False, "reason": str(exc)}


def query_stk_status(checkout_request_id: str) -> dict:
    """
    Ask Safaricom directly for the status of a CheckoutRequestID, instead of
    only trusting the (sometimes ambiguous/delayed) async callback.
    https://developer.safaricom.co.ke/APIs -> STK Push Query
    """
    shortcode = os.getenv("MPESA_SHORTCODE", "").strip()
    passkey = os.getenv("MPESA_PASSKEY", "").strip()
    if not shortcode or not passkey:
        return {"error": "missing MPESA_SHORTCODE or MPESA_PASSKEY"}

    token, token_err = _get_daraja_access_token()
    if not token:
        return {"error": token_err}

    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    password = base64.b64encode(
        f"{shortcode}{passkey}{timestamp}".encode("utf-8")
    ).decode("utf-8")

    payload = {
        "BusinessShortCode": shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "CheckoutRequestID": checkout_request_id,
    }

    url = f"{_daraja_base_url()}/mpesa/stkpushquery/v1/query"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"[MPESA][QUERY_RESPONSE] checkout_request_id={checkout_request_id} data={data}")
            return data
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="ignore")
        print(f"[MPESA][QUERY_HTTP_ERROR] status={err.code} body={detail}")
        return {"error": f"query http {err.code}: {detail}"}
    except Exception as exc:
        print(f"[MPESA][QUERY_EXCEPTION] {exc!r}")
        return {"error": str(exc)}


@firestore.transactional
def apply_charge_success(transaction, pledge_ref, db, amount_fallback, receipt_number=None):
    pledge_snap = pledge_ref.get(transaction=transaction)
    if not pledge_snap.exists:
        return "ignored"

    pledge_data = pledge_snap.to_dict() or {}
    if pledge_data.get("status") == "success":
        return "duplicate"

    project_id = pledge_data.get("project_id") or pledge_data.get("projectId")
    amount = pledge_data.get("amount", amount_fallback)
    project_ref = db.collection("projects").document(project_id) if project_id else None
    project_snap = project_ref.get(transaction=transaction) if project_ref else None

    # Keep the pledge doc as the payment record / status tracker for the frontend.
    transaction.update(
        pledge_ref,
        {
            "status": "success",
            "paidAt": SERVER_TIMESTAMP,
            "mpesaReceiptNumber": receipt_number,
        },
    )

    if project_ref and project_snap and project_snap.exists:
        # NOTE: SERVER_TIMESTAMP sentinels are NOT allowed inside arrays,
        # so pledgedAt must be a real datetime.
        pledger_entry = {
            "amount": amount,
            "name": pledge_data.get("name") or "Anonymous",
            "email": pledge_data.get("email") or "",
            "phoneNumber": pledge_data.get("phone") or "",
            "pledgedAt": datetime.now(timezone.utc),
            "reference": pledge_ref.id,
            "mpesaReceiptNumber": receipt_number,
        }
        transaction.update(
            project_ref,
            {
                "pledgers": firestore.ArrayUnion([pledger_entry]),
                "amountRaised": firestore.Increment(amount),
                "backersCount": firestore.Increment(1),
            },
        )
    else:
        print(
            f"[MPESA][PROJECT_MISSING] pledge={pledge_ref.id} project_id={project_id} "
            f"- payment succeeded but project doc not found, pledger not recorded"
        )

    return "updated"


def _extract_callback_metadata(items: list[dict]) -> dict:
    parsed = {}
    for item in items or []:
        name = item.get("Name")
        if name:
            parsed[name] = item.get("Value")
    return parsed


def handle_daraja_callback(payload: dict) -> tuple[dict, int]:
    print(f"[MPESA][CALLBACK_RAW] {payload}")

    body = payload.get("Body") or {}
    stk_callback = body.get("stkCallback") or {}
    checkout_request_id = str(stk_callback.get("CheckoutRequestID") or "").strip()
    result_code = stk_callback.get("ResultCode")
    result_desc = stk_callback.get("ResultDesc") or ""

    print(
        f"[MPESA][CALLBACK_PARSED] checkout_request_id={checkout_request_id} "
        f"result_code={result_code} result_desc={result_desc!r}"
    )

    if not checkout_request_id:
        print("[MPESA][CALLBACK_ERROR] missing CheckoutRequestID in payload")
        return {"error": "missing CheckoutRequestID"}, 400

    db = get_db()
    matches = list(
        db.collection("pledges")
        .where("checkoutRequestId", "==", checkout_request_id)
        .limit(1)
        .stream()
    )

    if not matches:
        print(
            f"[MPESA][CALLBACK_UNMATCHED] no pledge found for "
            f"checkout_request_id={checkout_request_id}"
        )
        return {
            "status": "ignored",
            "reason": "pledge not found for CheckoutRequestID",
            "checkoutRequestId": checkout_request_id,
        }, 200

    pledge_ref = matches[0].reference
    pledge_data = matches[0].to_dict() or {}
    reference = pledge_ref.id
    print(f"[MPESA][CALLBACK_MATCHED] reference={reference} pledge_data={pledge_data}")

    if int(result_code) == 0:
        meta_items = (stk_callback.get("CallbackMetadata") or {}).get("Item") or []
        meta = _extract_callback_metadata(meta_items)
        raw_amount = meta.get("Amount")
        amount_fallback = (
            float(raw_amount)
            if isinstance(raw_amount, (int, float))
            else float(pledge_data.get("amount") or 0)
        )

        print(f"[MPESA][CALLBACK_SUCCESS_META] {meta}")

        outcome = apply_charge_success(
            db.transaction(),
            pledge_ref,
            db,
            amount_fallback,
            meta.get("MpesaReceiptNumber"),
        )
        print(f"[MPESA][CALLBACK_SUCCESS_OUTCOME] reference={reference} outcome={outcome}")
        return {
            "status": "ok",
            "outcome": outcome,
            "reference": reference,
            "mpesaReceiptNumber": meta.get("MpesaReceiptNumber"),
        }, 200

    # Codes that genuinely mean "this attempt is done, no point waiting more":
    # user cancelled, wrong PIN, insufficient funds, request expired.
    TERMINAL_FAILURE_CODES = {1032, 2001, 1, 1019}
    is_terminal = int(result_code) in TERMINAL_FAILURE_CODES

    snap = pledge_ref.get()
    already_succeeded = snap.exists and (snap.to_dict() or {}).get("status") == "success"

    if is_terminal:
        print(
            f"[MPESA][CALLBACK_TERMINAL_FAILURE] reference={reference} "
            f"result_code={result_code} result_desc={result_desc!r}"
        )
        if not already_succeeded:
            pledge_ref.update({"status": "failed", "failureReason": result_desc})
        outcome = "failed"
    else:
        # Ambiguous code (e.g. 1037 timeout, 9999/1025 gateway errors): don't
        # flip to "failed" yet - this can mean the result genuinely isn't
        # known yet. Record it but leave status as "pending" so the frontend
        # keeps waiting (it has its own timeout) and a manual STK Push Query
        # can be used to check again later.
        print(
            f"[MPESA][CALLBACK_AMBIGUOUS] reference={reference} "
            f"result_code={result_code} result_desc={result_desc!r} - "
            f"leaving status as pending, not marking failed"
        )
        if not already_succeeded:
            pledge_ref.update(
                {
                    "lastResultCode": result_code,
                    "lastResultDesc": result_desc,
                }
            )
        outcome = "ambiguous_pending"

    return {
        "status": "ok",
        "outcome": outcome,
        "reference": reference,
        "resultCode": result_code,
        "resultDesc": result_desc,
    }, 200