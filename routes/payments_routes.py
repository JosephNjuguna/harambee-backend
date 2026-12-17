from django.urls import path
from features.payments.views import (
    daraja_callback_view,
    pledge_initiate_view,
    pledge_status_view,
)

urlpatterns = [
    path("webhooks/daraja/", daraja_callback_view, name="daraja_callback"),
    path("pledges/initiate", pledge_initiate_view, name="pledge_initiate"),
    path("pledges/<str:reference>/status/", pledge_status_view, name="pledge_status"),
]