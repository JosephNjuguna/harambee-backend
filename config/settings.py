"""Plain settings module (no framework). Import with: from config import settings"""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_list(key, default=""):
    return [v.strip() for v in os.getenv(key, default).split(",") if v.strip()]


DEBUG = os.getenv("DEBUG", "False").lower() == "true"   # DEBUG first

# Same env var as before, so existing tokens (signed with this key) stay valid.
SECRET_KEY = (
    os.getenv("DJANGO_SECRET_KEY")
    or os.getenv("SECRET_KEY")
    or ("dev-only-key" if DEBUG else None)
)
if not SECRET_KEY:
    raise RuntimeError("Set DJANGO_SECRET_KEY (or SECRET_KEY)")


def _host_pattern(host):
    # Django wrote wildcard subdomains as ".vercel.app"; Starlette writes "*.vercel.app".
    return "*" + host if host.startswith(".") else host


ALLOWED_HOSTS = [_host_pattern(h) for h in env_list("ALLOWED_HOSTS", "127.0.0.1,localhost")] + [
    "*.vercel.app",
    "*.ngrok-free.app",  # ngrok dev tunnel - needed for Daraja sandbox callbacks
    "*.ngrok-free.dev",  # ngrok has used both suffixes at different times
]

CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS", "http://localhost:5173")
CORS_ALLOWED_ORIGIN_REGEX = r"^https://harambee-frontend.*\.vercel\.app$"
CORS_ALLOW_METHODS = ["DELETE", "GET", "OPTIONS", "PATCH", "POST", "PUT"]
CORS_ALLOW_HEADERS = [
    "accept",
    "authorization",
    "content-type",
    "user-agent",
    "x-csrftoken",
    "x-requested-with",
    "x-user-email",
    "x-user-name",
]

HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
