import re

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def validate_signup(data):
    """Return (cleaned_data, None) or (None, error_message)."""
    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    if not isinstance(name, str) or not name.strip():
        return None, "Name is required."
    if not isinstance(email, str) or "/" in email or not EMAIL_RE.match(email.strip()):
        return None, "A valid email is required."
    if not isinstance(password, str) or len(password) < 8:
        return None, "Password must be at least 8 characters."

    return {"name": name.strip(), "email": email.strip().lower(), "password": password}, None


def validate_login(data):
    """Return cleaned data, or None if email/password are missing."""
    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not isinstance(password, str) or not email.strip() or not password:
        return None
    return {"email": email.strip().lower(), "password": password}
