"""
Core: Restaurant settings (singleton), Activity log, Service suggestions, Quick Menu items.
"""
import uuid
from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils.text import slugify


def get_restaurant():
    """Return the single RestaurantSettings instance, create if needed."""
    obj, _ = RestaurantSettings.objects.get_or_create(
        pk=uuid.UUID("00000000-0000-0000-0000-000000000001"),
        defaults={
            "name": "Restaurant & Bar",
            "phone": "",
            "email": "",
            "address": "",
            "tagline": "Thank you for dining with us",
        },
    )
    return obj


class RestaurantSettings(models.Model):
    """Single row: restaurant details for receipts and branding. Admin only edit."""

    id = models.UUIDField(
        primary_key=True,
        default=uuid.UUID("00000000-0000-0000-0000-000000000001"),
        editable=False,
    )
    name = models.CharField(max_length=200, default="Restaurant & Bar")
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    tagline = models.CharField(max_length=200, blank=True)
    logo = models.ImageField(upload_to="restaurant/", blank=True, null=True)
    favicon = models.ImageField(upload_to="restaurant/", blank=True, null=True, help_text="Browser tab icon (e.g. .ico or .png).")
    terms_of_use = models.TextField(blank=True, help_text="Terms of use text shown to users before first use. Leave blank for default.")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Restaurant settings"
        verbose_name_plural = "Restaurant settings"

    def __str__(self):
        return self.name


class ActivityLog(models.Model):
    """Audit log: who did what and when."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="activity_logs",
    )
    action = models.CharField(max_length=50)  # e.g. login, sale_completed, order_created
    message = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    extra_data = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} – {self.created_at}"


class Notification(models.Model):
    """In-app notification for admins: every significant system event."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    message = models.CharField(max_length=500)
    link = models.CharField(max_length=500, blank=True)  # e.g. /sales/orders/, /core/logs/
    action_type = models.CharField(max_length=50, blank=True)  # e.g. sale_completed, order_created
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.message[:50]} – {self.created_at}"


class ServiceSuggestion(models.Model):
    """Suggestion from waiter/staff to improve service. Read-only for waiter after submit."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="service_suggestions",
    )
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    admin_notes = models.TextField(blank=True)  # Admin only

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Suggestion by {self.user} – {self.created_at.date()}"


class MenuItem(models.Model):
    """
    Quick menu item: name, price, optional discount, photo. Displayed on customer menu.
    Each MenuItem has an associated ProductVariant (created automatically) for cart/orders.
    Admin only: add, edit, delete.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    menu_discount_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0"),
        blank=True,
        help_text="Optional discount % (e.g. 10 for 10% off)",
    )
    image = models.ImageField(upload_to="menu_items/%Y/%m/", blank=True, null=True)
    category = models.ForeignKey(
        "products.Category",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="menu_items",
    )
    order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(
        default=True,
        help_text="Show on customer menu when checked",
    )
    variant = models.OneToOneField(
        "products.ProductVariant",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="menu_item",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category__order", "order", "name"]

    def __str__(self):
        return self.name
