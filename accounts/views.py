from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_POST

from .forms import UserCreateForm, UserEditForm, UserSetPasswordForm
from .models import User
from .permissions import admin_required

app_name = "accounts"


class LoginView(auth_views.LoginView):
    """Login: redirect waiters to waiter portal, others to POS. Log activity."""
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def get_success_url(self):
        if self.request.user.is_waiter:
            return reverse_lazy("core:waiter_portal")
        return reverse_lazy("sales:pos")

    def form_valid(self, form):
        from core.views import log_action
        response = super().form_valid(form)
        log_action(self.request.user, "login", f"User {self.request.user.username} logged in")
        return response


LogoutView = auth_views.LogoutView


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
