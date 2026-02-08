"""
Inventory: StockTransaction only. Stock is NEVER updated directly.
All changes go through StockTransaction; running balance is stored per transaction.
"""
import uuid
from django.db import models
from django.conf import settings
from products.models import ProductVariant


class StockTransaction(models.Model):
    """
    Single source of truth for stock. Type IN/OUT/ADJUSTMENT; source links to reason.
    Running balance after this transaction is stored for fast current-stock lookup.
    """

    class TransactionType(models.TextChoices):
        IN = "in", "In"
        OUT = "out", "Out"
        ADJUSTMENT = "adjustment", "Adjustment"

    class Source(models.TextChoices):
        SALE = "sale", "Sale"
        PURCHASE = "purchase", "Purchase"
        DAMAGE = "damage", "Damage"
        ADJUSTMENT = "adjustment", "Adjustment"
        RETURN = "return", "Return"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.PROTECT,
        related_name="stock_transactions",
    )
    transaction_type = models.CharField(
        max_length=20,
        choices=TransactionType.choices,
    )
    source = models.CharField(
        max_length=20,
        choices=Source.choices,
        help_text="Business reason for the movement",
    )
    quantity = models.IntegerField(help_text="Positive for IN, positive for OUT (effect is applied by type)")
    # Balance after this transaction (denormalized for fast current-stock)
    balance_after = models.IntegerField(null=True, blank=True)
    # Optional reference: e.g. sale_id, purchase_id (stored as string or JSON)
    reference_type = models.CharField(max_length=50, blank=True)  # e.g. "sale", "purchase"
    reference_id = models.CharField(max_length=100, blank=True, db_index=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_transactions",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["variant", "-created_at"]),
        ]

    def __str__(self):
        return f"{self.variant} {self.transaction_type} {self.quantity} ({self.source})"
