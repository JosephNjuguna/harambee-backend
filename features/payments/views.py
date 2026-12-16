import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from features.payments.services import handle_paystack_webhook, verify_paystack_signature


@csrf_exempt
@require_POST
def paystack_webhook_view(request):
    signature = request.headers.get("x-paystack-signature")
    if not verify_paystack_signature(request.body, signature):
        return JsonResponse({"error": "Invalid Paystack signature"}, status=401)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({"error": "Invalid JSON payload"}, status=400)

    result = handle_paystack_webhook(payload)
    return JsonResponse(result, status=200)