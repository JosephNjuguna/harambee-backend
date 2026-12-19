import json
from datetime import date, datetime, time
from decimal import Decimal
from uuid import UUID

from fastapi import Request
from fastapi.responses import JSONResponse


def _default(obj):
    # Same output the old Django JsonResponse produced, so the frontend sees no difference.
    if isinstance(obj, datetime):
        text = obj.isoformat()
        if obj.microsecond:
            text = text[:23] + text[26:]
        return text.removesuffix("+00:00") + "Z" if text.endswith("+00:00") else text
    if isinstance(obj, date):
        return obj.isoformat()
    if isinstance(obj, time):
        text = obj.isoformat()
        if obj.microsecond:
            text = text[:12] + text[15:]
        return text
    if isinstance(obj, (Decimal, UUID)):
        return str(obj)
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


class ApiJSONResponse(JSONResponse):
    """JSONResponse that can also serialise Firestore datetimes."""

    def render(self, content):
        return json.dumps(
            content, ensure_ascii=False, allow_nan=False, separators=(",", ":"), default=_default
        ).encode("utf-8")


def json_response(data, status=200, headers=None):
    return ApiJSONResponse(data, status_code=status, headers=headers)


class InvalidJSON(Exception):
    """The request body is not valid JSON."""


async def read_json(request: Request, empty=b"{}"):
    """Parse the request body. An empty body is parsed as `empty`. Raises InvalidJSON."""
    raw = await request.body()
    try:
        return json.loads(raw or empty)
    except ValueError as exc:  # JSONDecodeError and UnicodeDecodeError are both ValueErrors
        raise InvalidJSON() from exc
