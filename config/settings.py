import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

def env_list(key, default=""):
    return [v.strip() for v in os.getenv(key, default).split(",") if v.strip()]

DEBUG = os.getenv("DEBUG", "False").lower() == "true"   # DEBUG first

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY") or ("dev-only-key" if DEBUG else None)
if not SECRET_KEY:
    raise RuntimeError("Set DJANGO_SECRET_KEY")

ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "127.0.0.1,localhost") + [
    ".vercel.app",
    ".ngrok-free.app",  # ngrok dev tunnel - needed for Daraja sandbox callbacks
    ".ngrok-free.dev",  # ngrok has used both suffixes at different times
]

# Needed alongside ALLOWED_HOSTS so Django trusts POSTs (like the Daraja
# webhook) arriving over the ngrok tunnel's HTTPS origin.
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS", "") + [
    "https://*.vercel.app",
    "https://*.ngrok-free.app",
    "https://*.ngrok-free.dev",
]

INSTALLED_APPS=["corsheaders"]
MIDDLEWARE=["corsheaders.middleware.CorsMiddleware", "django.middleware.common.CommonMiddleware"]
ROOT_URLCONF="routes.urls"
WSGI_APPLICATION="config.wsgi.application"
ASGI_APPLICATION="config.asgi.application"
DATABASES={"default":{"ENGINE":"django.db.backends.sqlite3","NAME":BASE_DIR/"db.sqlite3"}}
CORS_ALLOWED_ORIGINS=env_list("CORS_ALLOWED_ORIGINS", "http://localhost:5173")

CORS_ALLOWED_ORIGIN_REGEXES = [r"^https://harambee-frontend.*\.vercel\.app$"]

from corsheaders.defaults import default_headers
CORS_ALLOW_HEADERS = list(default_headers) + ["x-user-email", "x-user-name"]

LANGUAGE_CODE="en-us"
TIME_ZONE="UTC"
USE_I18N=True
USE_TZ=True
DEFAULT_AUTO_FIELD="django.db.models.BigAutoField"
