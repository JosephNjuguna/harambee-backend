"""Our own bearer-token auth. Features import from here to protect endpoints.

For FastAPI routes, add the dependency and you get the signed-in user:

    from fastapi import Depends
    from config.auth import require_user

    def my_view(user: dict = Depends(require_user)):
        creator_id = user["email"]
        creator_name = user["name"]

It answers 401 automatically when the token is missing, invalid or expired.
Inside a handler you can also call current_user(request) yourself (None if not signed in).
"""
import time

import jwt
from fastapi import HTTPException, Request

from config import settings
from config.http import json_response

TOKEN_LIFETIME_SECONDS = 7 * 24 * 60 * 60  # 7 days
ALGORITHM = "HS256"

UNAUTHORIZED_DETAIL = "Unauthorized: missing, invalid or expired token."
UNAUTHORIZED_HEADERS = {"WWW-Authenticate": 'Bearer realm="api"'}


def create_token(email, name):
    now = int(time.time())
    payload = {
        "sub": email,
        "email": email,
        "name": name,
        "iat": now,
        "exp": now + TOKEN_LIFETIME_SECONDS,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token):
    """Return the token's claims, or None if it is invalid or expired."""
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None


def verify_request(request):
    """Return the raw claims from 'Authorization: Bearer <token>', or None."""
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    return verify_token(header[len("Bearer "):].strip())


def current_user(request):
    """Return {"email", "name"} for the signed-in user, or None."""
    claims = verify_request(request)
    if not claims or "email" not in claims:
        return None
    return {"email": claims["email"], "name": claims.get("name", "")}


def _with_name(user):
    if not user.get("name"):
        user["name"] = user["email"].split("@")[0]
    return user


def unauthorized_response():
    """A ready-made 401 response, for handlers that check auth themselves."""
    return json_response({"detail": UNAUTHORIZED_DETAIL}, status=401, headers=UNAUTHORIZED_HEADERS)


def require_user(request: Request):
    """FastAPI dependency: the signed-in user, or a 401."""
    user = current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail=UNAUTHORIZED_DETAIL, headers=UNAUTHORIZED_HEADERS)
    return _with_name(user)
