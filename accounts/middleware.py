"""Middleware: redirect authenticated users who have not accepted terms to the terms page."""
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.deprecation import MiddlewareMixin


class TermsAcceptanceMiddleware(MiddlewareMixin):
    """If user is authenticated and has not accepted terms, redirect to terms page (except terms, logout, login)."""

    def process_request(self, request):
        if not request.user.is_authenticated:
            return None
        if getattr(request.user, "terms_accepted_at", None) is not None:
            return None
        path = request.path
        if path.startswith("/accounts/terms") or path == "/accounts/logout/" or path == "/accounts/login/":
            return None
        if path.startswith("/admin/"):
            return None
        return redirect(reverse("accounts:terms") + "?next=" + request.path)
