from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.LoginView.as_view(), name="login"),
    path("terms/", views.terms, name="terms"),
    path("terms/accept/", views.terms_accept, name="terms_accept"),
    path(
        "logout/",
        auth_views.LogoutView.as_view(next_page=reverse_lazy("accounts:login")),
        name="logout",
    ),
    path("users/", views.user_list, name="user_list"),
    path("users/add/", views.user_create, name="user_create"),
    path("users/<uuid:pk>/edit/", views.user_edit, name="user_edit"),
    path("users/<uuid:pk>/password/", views.user_set_password, name="user_set_password"),
    path("users/<uuid:pk>/toggle-active/", views.user_toggle_active, name="user_toggle_active"),
]
