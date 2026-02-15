from django.urls import path
from . import views

app_name = "core"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("settings/restaurant/", views.restaurant_settings, name="restaurant_settings"),
    path("logs/", views.activity_log_list, name="activity_log_list"),
    path("notifications/", views.notification_list, name="notification_list"),
    path("notifications/<uuid:pk>/read/", views.mark_notification_read, name="mark_notification_read"),
    path("notifications/read-all/", views.mark_all_notifications_read, name="mark_all_notifications_read"),
    path("tour/complete/", views.tour_complete, name="tour_complete"),
    path("menu-items/", views.menu_item_list, name="menu_item_list"),
    path("menu-items/add/", views.menu_item_create, name="menu_item_create"),
    path("menu-items/<uuid:pk>/edit/", views.menu_item_edit, name="menu_item_edit"),
    path("menu-items/<uuid:pk>/delete/", views.menu_item_delete, name="menu_item_delete"),
    path("waiter/", views.waiter_portal, name="waiter_portal"),
    path("waiter/suggestion/", views.waiter_suggestion_submit, name="waiter_suggestion_submit"),
]
