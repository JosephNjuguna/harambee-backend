from django.urls import path
from features.payments.views import (
    daraja_callback_view,
    pledge_initiate_view,
    pledge_query_view,
    pledge_status_view,
)

urlpatterns = [
    path("webhooks/payments", daraja_callback_view, name="daraja_callback"),
    path("initiate", pledge_initiate_view, name="pledge_initiate"),
    path("pledges/<str:reference>/status", pledge_status_view, name="pledge_status"),
    path("pledges/<str:reference>/query", pledge_query_view, name="pledge_query"),
]