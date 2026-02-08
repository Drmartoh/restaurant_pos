from django.urls import path
from . import views

app_name = "products"
urlpatterns = [
    path("", views.product_list, name="list"),
    path("add/", views.product_create, name="create"),
    path("categories/", views.category_list, name="category_list"),
    path("categories/add/", views.category_create, name="category_create"),
    path("categories/<uuid:pk>/edit/", views.category_edit, name="category_edit"),
    path("categories/<uuid:pk>/delete/", views.category_delete, name="category_delete"),
    path("<uuid:pk>/", views.product_detail, name="detail"),
    path("<uuid:pk>/edit/", views.product_edit, name="edit"),
    path("<uuid:pk>/delete/", views.product_delete, name="delete"),
    path("<uuid:product_pk>/variants/add/", views.variant_create, name="variant_create"),
    path("variants/<uuid:pk>/edit/", views.variant_edit, name="variant_edit"),
    path("variants/<uuid:pk>/delete/", views.variant_delete, name="variant_delete"),
]
