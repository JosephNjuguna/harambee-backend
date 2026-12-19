import logging

from fastapi import Request
from starlette.concurrency import run_in_threadpool

from config.http import InvalidJSON, json_response, read_json

from . import services
from .serializers import validate_login, validate_signup

logger = logging.getLogger(__name__)


def _error(message, status):
    return json_response({"message": message}, status=status)


async def _body(request):
    try:
        data = await read_json(request)
    except InvalidJSON:
        return None
    return data if isinstance(data, dict) else None


async def signup(request: Request):
    data = await _body(request)
    if data is None:
        return _error("Invalid JSON body.", 400)

    cleaned, error = validate_signup(data)
    if error:
        return _error(error, 400)

    try:
        result = await run_in_threadpool(services.signup, **cleaned)
    except services.EmailAlreadyExists:
        return _error("Email already exists.", 409)
    except ValueError as exc:
        return _error(str(exc), 400)
    except Exception:
        logger.exception("Signup failed")
        return _error("Something went wrong.", 500)

    return json_response(result, status=201)


async def login(request: Request):
    data = await _body(request)
    if data is None:
        return _error("Invalid JSON body.", 400)

    cleaned = validate_login(data)
    if cleaned is None:
        return _error("Invalid email or password.", 401)

    try:
        result = await run_in_threadpool(services.login, **cleaned)
    except services.InvalidCredentials:
        return _error("Invalid email or password.", 401)
    except Exception:
        logger.exception("Login failed")
        return _error("Something went wrong.", 500)

    return json_response(result, status=200)
