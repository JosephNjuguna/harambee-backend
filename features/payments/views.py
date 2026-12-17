import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from config.firebase import verify_request
from features.payments.services import PaymentValidationError, initiate_pledge_payment


@csrf_exempt
@require_POST
def initiate_pledge_view(request):
    claims = verify_request(request)
    if not claims:
        return JsonResponse({"error": "Authentication required."}, status=401)

    try:
        body = json.loads(request.body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    try:
        result = initiate_pledge_payment(claims, body)
        return JsonResponse(result, status=202)
    except PaymentValidationError as exc:
        return JsonResponse({"error": exc.message}, status=exc.status_code)