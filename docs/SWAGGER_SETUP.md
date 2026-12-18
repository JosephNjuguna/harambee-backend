# Swagger UI integration

This bundle adds the OpenAPI specification, feature guides, a Swagger UI Django view and a feature-specific URL module.

## 1. Team approval for shared URL registration

The shared `routes/urls.py` is team-owned. Get approval before editing it. Once approved, add this one pattern to its existing `urlpatterns`:

```python
path("swagger/", include("routes.api_docs_routes")),
```

The imports should include:

```python
from django.urls import include, path
```

Do not replace existing URL patterns.

## 2. Run and open

```bash
python manage.py check
python manage.py runserver
```

Open:
- Swagger UI: http://127.0.0.1:8000/swagger/
- OpenAPI YAML: http://127.0.0.1:8000/swagger/openapi.yaml

Swagger UI assets load from `unpkg.com`, so the browser needs internet access.

## 3. Authorize protected endpoints

1. Execute signup or login using a test account.
2. Copy the returned `token`.
3. Click **Authorize** in Swagger UI.
4. Paste the token only; do not add the word `Bearer`.
5. Execute protected operations.

## 4. Dependencies

No new Python dependency is required. The implementation uses Django's existing HTTP response and URL routing. Swagger UI's browser assets are loaded from a CDN.

## 5. Security review

Review `docs/api/payments.md` before production. Do not merge the shared URL include without approval from the route owner.
