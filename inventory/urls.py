from django.urls import path
from . import views

app_name = "inventory"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("alerts/", views.low_stock_alerts, name="alerts"),
    path("stock-in/", views.stock_in, name="stock_in"),
    path("stock-in/<uuid:variant_id>/", views.stock_in, name="stock_in_variant"),
    path("stock-out/", views.stock_out, name="stock_out"),
    path("stock-out/<uuid:variant_id>/", views.stock_out, name="stock_out_variant"),
    path("stock-adjust/", views.stock_adjust, name="stock_adjust"),
    path("stock-adjust/<uuid:variant_id>/", views.stock_adjust, name="stock_adjust_variant"),
    path("variant/<uuid:variant_id>/", views.variant_stock, name="variant_stock"),
]
