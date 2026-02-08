from django.urls import path
from . import views

app_name = "reports"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("daily/", views.daily_sales, name="daily"),
    path("monthly/", views.monthly_summary, name="monthly"),
    path("stock-valuation/", views.stock_valuation, name="stock_valuation"),
    path("moving/", views.moving_items, name="moving"),
]
