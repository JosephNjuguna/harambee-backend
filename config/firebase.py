"""
Firebase setup for the whole backend. This is the ONLY place Firebase is configured.

Features never call firebase_admin.initialize_app() themselves. They import from here:

    from config.firebase import get_db, get_auth, get_bucket, verify_id_token, SERVER_TIMESTAMP

    db = get_db()                                   # Firestore client
    db.collection("projects").document(pid).set({"title": "Water Tank", "created": SERVER_TIMESTAMP})

    uid = verify_id_token(token)["uid"]             # check a token sent by the React app
    blob = get_bucket().blob("avatars/x.png")       # Cloud Storage

Nothing connects to Firebase until the first get_*() call, so the server still starts
for devs who have not added credentials yet.

Credentials (set in .env, see docs/FIREBASE.md):
    FIREBASE_CREDENTIALS_PATH  path to the service-account JSON (default: firebase-service-account.json)
    FIREBASE_CREDENTIALS_JSON  the whole JSON as one line (use this on Vercel/Render/etc. instead of a file)
    FIREBASE_STORAGE_BUCKET    e.g. your-project-id.firebasestorage.app (only needed for Storage)
"""
import json
import os
import threading
from pathlib import Path

import firebase_admin
from dotenv import load_dotenv
from firebase_admin import auth as _auth
from firebase_admin import credentials, firestore, storage
from firebase_admin.firestore import SERVER_TIMESTAMP  # noqa: F401  (re-exported for features)

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")  # so standalone scripts (check_firebase.py) also see .env

_init_lock = threading.Lock()


class FirebaseConfigError(RuntimeError):
    """Raised when Firebase credentials/settings are missing or invalid."""


def _load_credentials():
    raw_json = os.getenv("FIREBASE_CREDENTIALS_JSON", "").strip()
    if raw_json:
        try:
            return credentials.Certificate(json.loads(raw_json))
        except (ValueError, KeyError) as exc:
            raise FirebaseConfigError(
                "FIREBASE_CREDENTIALS_JSON is set but is not a valid service-account JSON."
            ) from exc

    path = Path(os.getenv("FIREBASE_CREDENTIALS_PATH", "firebase-service-account.json"))
    if not path.is_absolute():
        path = BASE_DIR / path
    if not path.exists():
        raise FirebaseConfigError(
            f"Firebase credentials not found at {path}. Download a service-account key from "
            "Firebase Console and set FIREBASE_CREDENTIALS_PATH (see docs/FIREBASE.md)."
        )
    return credentials.Certificate(str(path))


def get_app():
    """Return the shared Firebase app, creating it on first use (thread-safe)."""
    try:
        return firebase_admin.get_app()
    except ValueError:
        pass
    with _init_lock:
        try:
            return firebase_admin.get_app()
        except ValueError:
            options = {}
            bucket_name = os.getenv("FIREBASE_STORAGE_BUCKET", "").strip()
            if bucket_name:
                options["storageBucket"] = bucket_name
            return firebase_admin.initialize_app(_load_credentials(), options or None)


def get_db():
    """Firestore client."""
    return firestore.client(app=get_app())


def get_auth():
    """firebase_admin.auth module bound to the shared app's default instance.

    Example: get_auth().create_user(email=..., password=...)
    """
    get_app()  # make sure the app exists before auth functions run
    return _auth


def get_bucket():
    """Default Cloud Storage bucket (needs FIREBASE_STORAGE_BUCKET)."""
    if not os.getenv("FIREBASE_STORAGE_BUCKET", "").strip():
        raise FirebaseConfigError("Set FIREBASE_STORAGE_BUCKET in .env to use Cloud Storage.")
    return storage.bucket(app=get_app())


def verify_id_token(id_token, check_revoked=False):
    """Verify a Firebase ID token from the frontend. Returns the decoded claims (has 'uid')."""
    return _auth.verify_id_token(id_token, app=get_app(), check_revoked=check_revoked)


def verify_request(request):
    """Read 'Authorization: Bearer <token>' from a Django request and verify it.

    Returns the decoded claims, or None if the header is missing/invalid/expired.
    """
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    try:
        return verify_id_token(header[len("Bearer "):].strip())
    except (ValueError, _auth.InvalidIdTokenError, _auth.ExpiredIdTokenError,
            _auth.RevokedIdTokenError, _auth.CertificateFetchError):
        return None
