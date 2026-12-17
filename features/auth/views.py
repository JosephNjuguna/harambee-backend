import json
import logging

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import services
from .serializers import validate_login, validate_signup

logger = logging.getLogger(__name__)


def _error(message, status):
    return JsonResponse({"message": message}, status=status)


def _body(request):
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


@csrf_exempt
@require_POST
def signup(request):
    data = _body(request)
    if data is None:
        return _error("Invalid JSON body.", 400)

    cleaned, error = validate_signup(data)
    if error:
        return _error(error, 400)

    try:
        result = services.signup(**cleaned)
    except services.EmailAlreadyExists:
        return _error("Email already exists.", 409)
    except ValueError as exc:
        return _error(str(exc), 400)
    except Exception:
        logger.exception("Signup failed")
        return _error("Something went wrong.", 500)

    return JsonResponse(result, status=201)


@csrf_exempt
@require_POST
def login(request):
    data = _body(request)
    if data is None:
        return _error("Invalid JSON body.", 400)

    cleaned = validate_login(data)
    if cleaned is None:
        return _error("Invalid email or password.", 401)

    try:
        result = services.login(**cleaned)
    except services.InvalidCredentials:
        return _error("Invalid email or password.", 401)
    except Exception:
        logger.exception("Login failed")
        return _error("Something went wrong.", 500)

    return JsonResponse(result, status=200)