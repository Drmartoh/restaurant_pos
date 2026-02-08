"""Expense tracking for restaurant/bar."""
import uuid
from decimal import Decimal
from django.db import models
from django.conf import settings


class Expense(models.Model):
    """Record an expense (ingredients, utilities, etc.)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    date = models.DateField()
    category = models.CharField(max_length=100)  # e.g. Ingredients, Utilities, Rent
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses_recorded",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return f"{self.date} – {self.category} – {self.amount}"
