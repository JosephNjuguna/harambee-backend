from django.urls import path

from features.payments.views import initiate_pledge_view

urlpatterns = [
    path("pledges/initiate", initiate_pledge_view, name="initiate_pledge"),
]