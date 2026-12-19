"""Harambee backend (FastAPI).

Run locally:   python run_server.py        (or: uvicorn main:app --reload)
Auto docs:     http://127.0.0.1:8000/docs  and  /redoc
Vercel looks for the `app` object in this file.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from config import settings
from config.http import ApiJSONResponse
from routes.urls import register_routes


def create_app() -> FastAPI:
    app = FastAPI(
        title="Harambee API",
        version="1.0.0",
        default_response_class=ApiJSONResponse,
    )

    # Added first = runs inside CORS, so even a rejected host still gets CORS headers.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.ALLOWED_HOSTS)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ALLOWED_ORIGINS,
        allow_origin_regex=settings.CORS_ALLOWED_ORIGIN_REGEX,
        allow_methods=settings.CORS_ALLOW_METHODS,
        allow_headers=settings.CORS_ALLOW_HEADERS,
    )

    register_routes(app)
    return app


app = create_app()
