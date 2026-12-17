from django.urls import path
from features.payments.views import (
    paystack_webhook_view,
    pledge_initiate_view,
    pledge_status_view,
)

urlpatterns = [
    path("webhooks/paystack", paystack_webhook_view, name="paystack_webhook"),
    path("pledges/initiate", pledge_initiate_view, name="pledge_initiate"),
    path("pledges/<str:reference>/status/", pledge_status_view, name="pledge_status"),
]