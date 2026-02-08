from django.urls import path
from . import views

app_name = "sales"
urlpatterns = [
    path("", views.pos, name="pos"),
    path("cart/add/", views.cart_add, name="cart_add"),
    path("cart/update/<uuid:item_id>/", views.cart_update, name="cart_update"),
    path("cart/remove/<uuid:item_id>/", views.cart_remove, name="cart_remove"),
    path("cart/totals/", views.cart_totals, name="cart_totals"),
    path("cart/discount/", views.apply_discount, name="apply_discount"),
    path("complete/", views.complete_sale, name="complete_sale"),
    path("receipt/<uuid:sale_id>/", views.receipt, name="receipt"),
    path("history/", views.sale_list, name="list"),
    path("void/<uuid:sale_id>/", views.sale_void, name="void"),
    # Staff: orders from menu link / counter
    path("orders/", views.order_list, name="order_list"),
    path("orders/<uuid:order_id>/", views.order_detail, name="order_detail"),
    path("orders/<uuid:order_id>/status/", views.order_status, name="order_status"),
    path("orders/<uuid:order_id>/waiter/", views.order_assign_waiter, name="order_assign_waiter"),
    path("orders/<uuid:order_id>/complete/", views.order_complete_to_sale, name="order_complete_to_sale"),
]
