from django.urls import path
from features.payments.views import paystack_webhook_view

urlpatterns = [
    path("webhooks/paystack", paystack_webhook_view, name="paystack_webhook"),
]