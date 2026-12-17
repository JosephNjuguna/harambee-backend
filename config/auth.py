"""Our own bearer-token auth. Features import from here to protect endpoints:

    from config.auth import current_user

    user = current_user(request)          # None if missing/invalid/expired token
    if user is None:
        return JsonResponse({"message": "Unauthorized"}, status=401)
    creator_id = user["email"]
    creator_name = user["name"]
"""
import time

import jwt
from django.conf import settings

TOKEN_LIFETIME_SECONDS = 7 * 24 * 60 * 60  # 7 days
ALGORITHM = "HS256"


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