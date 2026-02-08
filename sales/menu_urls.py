from django.urls import path
from . import menu_views

app_name = "menu"
urlpatterns = [
    path("", menu_views.menu, name="menu"),
    path("cart/", menu_views.menu_cart, name="menu_cart"),
    path("cart/add/", menu_views.menu_cart_add, name="menu_cart_add"),
    path("cart/update/", menu_views.menu_cart_update, name="menu_cart_update"),
    path("checkout/", menu_views.menu_checkout, name="menu_checkout"),
    path("place-order/", menu_views.menu_place_order, name="menu_place_order"),
    path("confirm/<uuid:order_id>/", menu_views.menu_confirm, name="menu_confirm"),
    path("order/<uuid:order_id>/pay/", menu_views.menu_pay, name="menu_pay"),
    path("order/<uuid:order_id>/pay/success/", menu_views.menu_pay_success, name="menu_pay_success"),
    path("receipt/<uuid:order_id>/", menu_views.menu_receipt, name="menu_receipt"),
    path("feedback/<uuid:order_id>/", menu_views.menu_feedback, name="menu_feedback"),
    path("qr/", menu_views.menu_qr, name="menu_qr"),
]
