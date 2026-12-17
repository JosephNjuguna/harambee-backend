from django.urls import path

from features.auth import views

urlpatterns = [
    path("signup", views.signup),
    path("login", views.login),
]
