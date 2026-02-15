"""
Custom User model with role-based access (Admin, Cashier).
Admin: full CRUD (products, inventory, users), Django admin access.
Cashier: POS/sales, view products/inventory/reports only.
"""
import uuid
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    """Custom manager for User."""

    def create_user(self, username, email=None, password=None, **extra_fields):
        if not username:
            raise ValueError("Users must have a username.")
        email = self.normalize_email(email or f"{username}@local")
        # Only superuser/create_superuser sets is_staff; normal users get role-based is_staff in save()
        extra_fields.setdefault("is_staff", False)
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", User.Role.ADMIN)
        return self.create_user(username, email, password, **extra_fields)


class User(AbstractUser):
    """Custom user with UUID and role (Admin, Cashier)."""

    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        CASHIER = "cashier", "Cashier"
        WAITER = "waiter", "Waiter / Waitress"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CASHIER,
    )
    settings = models.JSONField(default=dict, blank=True)
    terms_accepted_at = models.DateTimeField(null=True, blank=True, help_text="When the user accepted terms of use.")

    objects = UserManager()

    class Meta:
        permissions = [
            ("can_sell", "Can process sales (POS)"),
            ("can_manage_stock", "Can manage stock / inventory"),
            ("can_view_reports", "Can view reports"),
            ("can_manage_users", "Can manage users"),
            ("can_view_waiter_portal", "Can view waiter portal"),
        ]

    def __str__(self):
        return self.get_full_name() or self.username

    def save(self, *args, **kwargs):
        # Admin: Django admin. Cashier/Waiter: no Django admin
        if self.role == self.Role.ADMIN:
            self.is_staff = True
        else:
            self.is_staff = False
        super().save(*args, **kwargs)

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    def has_perm(self, perm, obj=None):
        if self.is_superuser:
            return True
        if perm == "accounts.can_sell":
            return self.role in (self.Role.ADMIN, self.Role.CASHIER)
        if perm == "accounts.can_manage_stock":
            return self.role == self.Role.ADMIN
        if perm == "accounts.can_view_reports":
            return self.role in (self.Role.ADMIN, self.Role.CASHIER, self.Role.WAITER)
        if perm == "accounts.can_manage_users":
            return self.role == self.Role.ADMIN
        if perm == "accounts.can_view_waiter_portal":
            return self.role == self.Role.WAITER or self.role == self.Role.ADMIN
        return super().has_perm(perm, obj)

    @property
    def is_waiter(self):
        return self.role == self.Role.WAITER
