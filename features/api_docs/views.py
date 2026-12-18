from pathlib import Path

from django.http import HttpResponse
from django.views.decorators.http import require_GET


PROJECT_ROOT = Path(__file__).resolve().parents[2]
OPENAPI_FILE = PROJECT_ROOT / "docs" / "api" / "openapi.yaml"


@require_GET
def openapi_spec(request):
    if not OPENAPI_FILE.is_file():
        return HttpResponse("OpenAPI specification not found.", status=404)
    return HttpResponse(
        OPENAPI_FILE.read_text(encoding="utf-8"),
        content_type="application/yaml; charset=utf-8",
    )


@require_GET
def swagger_ui(request):
    html = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Harambee API Documentation</title>
  <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css">
  <style>
    body { margin: 0; background: #fafafa; }
    .topbar { display: none; }
    .page-title { padding: 18px 24px; font: 600 22px system-ui, sans-serif; }
  </style>
</head>
<body>
  <div class="page-title">Harambee API Documentation</div>
  <div id="swagger-ui"></div>
  <script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
  <script>
    window.onload = function () {
      window.ui = SwaggerUIBundle({
        url: "/swagger/openapi.yaml",
        dom_id: "#swagger-ui",
        deepLinking: true,
        displayRequestDuration: true,
        presets: [SwaggerUIBundle.presets.apis],
        layout: "BaseLayout"
      });
    };
  </script>
</body>
</html>"""
    return HttpResponse(html, content_type="text/html; charset=utf-8")
