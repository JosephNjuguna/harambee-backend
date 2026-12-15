# Firebase is configured once in config/firebase.py - import from there, never initialise it here.
from config.firebase import get_db, get_auth, get_bucket, verify_id_token, SERVER_TIMESTAMP  # noqa: F401
