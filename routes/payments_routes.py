from django.urls import path
from features.payments.views import paystack_webhook_view
from features.payments.views import initiate_pledge_view

urlpatterns = [
    path("webhooks/paystack", paystack_webhook_view, name="paystack_webhook"),
    path("pledges/initiate", initiate_pledge_view, name="initiate_pledge"),
]