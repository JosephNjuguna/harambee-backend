

from django.urls import path

from features.api_docs import views


urlpatterns = [
    path("", views.swagger_ui, name="swagger-ui"),
    path("openapi.yaml", views.openapi_spec, name="openapi-spec"),
]
