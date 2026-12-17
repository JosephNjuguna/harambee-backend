# Firebase is configured once in config/firebase.py - import from there, never initialise it here.
from django.contrib.auth.hashers import check_password, make_password
from google.api_core.exceptions import AlreadyExists

from config.auth import create_token
from config.firebase import get_db, SERVER_TIMESTAMP

USERS_COLLECTION = "users"


class EmailAlreadyExists(Exception):
    pass


class InvalidCredentials(Exception):
    pass


def _user_ref(email):
    # The document ID is the email, so Firestore itself refuses duplicates.
    return get_db().collection(USERS_COLLECTION).document(email)


def _session(name, email):
    return {
        "token": create_token(email, name),
        "user": {"id": email, "name": name, "email": email},
    }


def signup(name, email, password):
    doc = {
        "name": name,
        "email": email,
        "password_hash": make_password(password),
        "created_at": SERVER_TIMESTAMP,
    }
    try:
        # .create() fails if the document already exists
        _user_ref(email).create(doc)
    except AlreadyExists as exc:
        raise EmailAlreadyExists() from exc
    return _session(name, email)


def login(email, password):
    snapshot = _user_ref(email).get()
    if not snapshot.exists:
        raise InvalidCredentials()

    data = snapshot.to_dict()
    if not check_password(password, data.get("password_hash", "")):
        raise InvalidCredentials()

    return _session(data["name"], data["email"])