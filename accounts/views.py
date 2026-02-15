from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .forms import UserCreateForm, UserEditForm, UserSetPasswordForm
from .models import User
from .permissions import admin_required

app_name = "accounts"

DEFAULT_TERMS = """By using this system you agree to:
• Use the system only for lawful business purposes and in line with your role.
• Keep your login details confidential and not share them with others.
• Not attempt to access areas or data you are not authorised to use.
• Report any errors or security concerns to your administrator.

The system owner may monitor activity for security and operational purposes. Continued use after acceptance constitutes agreement to these terms."""


class LoginView(auth_views.LoginView):
    """Login: redirect to terms if not accepted, then waiters to waiter portal, others to POS. Log activity."""
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def get_success_url(self):
        if self.request.user.terms_accepted_at is None:
            return reverse_lazy("accounts:terms")
        if self.request.user.is_waiter:
            return reverse_lazy("core:waiter_portal")
        return reverse_lazy("core:dashboard")

    def form_valid(self, form):
        from core.views import log_action
        response = super().form_valid(form)
        log_action(self.request.user, "login", f"User {self.request.user.username} logged in")
        return response


LogoutView = auth_views.LogoutView


@login_required
@require_GET
def terms(request):
    """Show terms of use; user must accept before using the system."""
    if request.user.terms_accepted_at is not None:
        if request.user.is_waiter:
            return redirect("core:waiter_portal")
        return redirect("core:dashboard")
    from core.models import get_restaurant
    restaurant = get_restaurant()
    terms_text = (restaurant.terms_of_use or "").strip() or DEFAULT_TERMS
    next_url = request.GET.get("next", "")
    return render(request, "accounts/terms.html", {"terms_text": terms_text, "next_url": next_url})


@login_required
@require_POST
def terms_accept(request):
    """Record that the user accepted terms and redirect to app."""
    request.user.terms_accepted_at = timezone.now()
    request.user.save(update_fields=["terms_accepted_at"])
    next_url = request.POST.get("next", "").strip()
    # Never redirect to POST-only URLs (e.g. /core/tour/complete/ would return 405)
    if next_url and next_url.startswith("/") and "//" not in next_url:
        if next_url.rstrip("/") != "/core/tour/complete":
            return redirect(next_url)
    if request.user.is_waiter:
        return redirect("core:waiter_portal")
    return redirect("core:dashboard")


@login_required
@admin_required()
def user_list(request):
    """List all users (Admin only)."""
    users = User.objects.all().order_by("username")
    return render(request, "accounts/user_list.html", {"users": users})


@login_required
@admin_required()
def user_create(request):
    """Create a new user (Admin only)."""
    if request.method == "POST":
        form = UserCreateForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("accounts:user_list")
    else:
        form = UserCreateForm()
    return render(request, "accounts/user_form.html", {"form": form, "title": "Add user"})


@login_required
@admin_required()
def user_edit(request, pk):
    """Edit user role and profile (Admin only). Cannot edit self's role if sole admin."""
    user = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        form = UserEditForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            return redirect("accounts:user_list")
    else:
        form = UserEditForm(instance=user)
    return render(request, "accounts/user_edit.html", {"form": form, "edit_user": user})


@login_required
@admin_required()
def user_set_password(request, pk):
    """Set password for a user (Admin only)."""
    user = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        form = UserSetPasswordForm(user, request.POST)
        if form.is_valid():
            form.save()
            return redirect("accounts:user_list")
    else:
        form = UserSetPasswordForm(user)
    return render(request, "accounts/user_set_password.html", {"form": form, "edit_user": user})


@login_required
@admin_required()
@require_POST
def user_toggle_active(request, pk):
    """Activate or deactivate a user (Admin only). Cannot deactivate self."""
    user = get_object_or_404(User, pk=pk)
    if user.pk == request.user.pk:
        return redirect("accounts:user_list")  # Don't deactivate yourself
    user.is_active = not user.is_active
    user.save()
    return redirect("accounts:user_list")
