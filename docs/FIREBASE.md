# Firebase in the Harambee backend

Firebase is configured in **one file: `config/firebase.py`**. Features import from it and never call
`firebase_admin.initialize_app()` themselves. Every `features/<name>/services.py` already has the import line.

## 1. Install

From the `harambee-backend` folder, with your virtual environment active:

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
```

`requirements.txt` includes `firebase-admin`, which gives Firestore, Auth, Storage and Cloud Messaging
(it installs `google-cloud-firestore` and `google-cloud-storage` for you). To install just Firebase:
`pip install firebase-admin`.

## 2. Get credentials (one person does this, then shares the key privately)

1. Firebase Console -> your project -> **Project settings -> Service accounts**.
2. Click **Generate new private key** and save the JSON as `firebase-service-account.json` in the
   `harambee-backend` folder. Do **not** commit it (`.gitignore` already blocks it). Share it with teammates
   through a private channel, never through GitHub or group chats with outsiders.
3. In the console, enable what you use: **Firestore Database**, **Authentication** (sign-in methods),
   **Storage** (for uploads).

## 3. Configure `.env`

Copy `.env.example` to `.env` and fill in:

| Variable | Purpose |
|---|---|
| `FIREBASE_CREDENTIALS_PATH` | Path to the service-account JSON (default `firebase-service-account.json`) |
| `FIREBASE_CREDENTIALS_JSON` | The whole JSON on one line. Use this when deploying, instead of a file |
| `FIREBASE_STORAGE_BUCKET` | Bucket name, only needed for Storage (shown in Console -> Storage) |

If both credential variables are set, `FIREBASE_CREDENTIALS_JSON` wins.

## 4. Test it

```bash
python check_firebase.py
```

You should see `[ OK ] Firestore write/read/delete`. It writes then deletes one document in a `_healthcheck`
collection.

## 5. Use it in a feature

```python
# features/projects/services.py
from config.firebase import get_db, get_bucket, SERVER_TIMESTAMP

def create_project(owner_uid, data):
    ref = get_db().collection("projects").document()
    ref.set({**data, "owner": owner_uid, "created_at": SERVER_TIMESTAMP})
    return ref.id
```

```python
# features/projects/views.py - protect an endpoint with the token the React app sends
from django.http import JsonResponse
from config.firebase import verify_request

def my_view(request):
    user = verify_request(request)          # None if missing/invalid token
    if user is None:
        return JsonResponse({"detail": "Unauthorized"}, status=401)
    uid = user["uid"]
    ...
```

The React app sends `Authorization: Bearer <idToken>`, where `idToken` comes from the Firebase JS SDK
(`await auth.currentUser.getIdToken()`).

### Available helpers

| Helper | Returns |
|---|---|
| `get_db()` | Firestore client |
| `get_auth()` | `firebase_admin.auth` (e.g. `get_auth().create_user(...)`) |
| `get_bucket()` | Cloud Storage bucket |
| `verify_id_token(token)` | Decoded claims (`uid`, `email`, ...); raises if invalid |
| `verify_request(request)` | Same, read from the Django request header; `None` if not valid |
| `SERVER_TIMESTAMP` | Firestore server-side timestamp sentinel |

## Troubleshooting

- **`FirebaseConfigError: credentials not found`** - the JSON is not at `FIREBASE_CREDENTIALS_PATH`, or `.env` is missing.
- **`403 / PermissionDenied`** - enable the Firestore API / create the database in the Console.
- **Storage errors** - set `FIREBASE_STORAGE_BUCKET` and enable Storage.
- **Server starts without credentials** - by design. Firebase only connects on the first `get_*()` call.
