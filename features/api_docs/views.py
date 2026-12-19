from pathlib import Path

from fastapi.responses import HTMLResponse, Response


PROJECT_ROOT = Path(__file__).resolve().parents[2]
OPENAPI_FILE = PROJECT_ROOT / "docs" / "api" / "openapi.yaml"


def openapi_spec():
    if not OPENAPI_FILE.is_file():
        return Response("OpenAPI specification not found.", status_code=404)
    return Response(
        OPENAPI_FILE.read_text(encoding="utf-8"),
        media_type="application/yaml; charset=utf-8",
    )


def swagger_ui():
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
    return HTMLResponse(html)
