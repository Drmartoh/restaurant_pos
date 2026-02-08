from django.contrib import admin
from .models import RestaurantSettings, ActivityLog, ServiceSuggestion, MenuItem, Notification


@admin.register(RestaurantSettings)
class RestaurantSettingsAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "updated_at")


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("action", "user", "message", "created_at")
    list_filter = ("action",)
    search_fields = ("message", "action")
    readonly_fields = ("user", "action", "message", "extra_data", "created_at")


@admin.register(ServiceSuggestion)
class ServiceSuggestionAdmin(admin.ModelAdmin):
    list_display = ("user", "message_short", "created_at")
    list_filter = ("created_at",)
    search_fields = ("message", "user__username")
    readonly_fields = ("user", "message", "created_at")
    fields = ("user", "message", "created_at", "admin_notes")

    def message_short(self, obj):
        return (obj.message or "")[:60] + "..." if len(obj.message or "") > 60 else (obj.message or "")
    message_short.short_description = "Message"


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "menu_discount_percent", "is_published", "order")
    list_filter = ("is_published", "category")
    search_fields = ("name",)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("recipient", "message_short", "action_type", "read", "created_at")
    list_filter = ("read", "action_type")
    search_fields = ("message", "recipient__username")
    readonly_fields = ("recipient", "message", "link", "action_type", "created_at")

    def message_short(self, obj):
        return (obj.message or "")[:60] + "..." if len(obj.message or "") > 60 else (obj.message or "")
    message_short.short_description = "Message"
