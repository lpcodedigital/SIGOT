"""Core authentication URLs (mounted under ``/api/v1/auth/``)."""

from django.urls import path

from apps.core.auth_views import LoginView, LogoutView, MeView, RefreshView, RegisterView

urlpatterns = [
    path("login", LoginView.as_view(), name="auth-login"),
    path("refresh", RefreshView.as_view(), name="auth-refresh"),
    path("logout", LogoutView.as_view(), name="auth-logout"),
    path("me", MeView.as_view(), name="auth-me"),
    path("register", RegisterView.as_view(), name="auth-register"),
]
