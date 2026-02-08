"""
Product catalog: Category, Product, ProductVariant.
Stock is NEVER stored here; inventory app holds StockTransaction and balance.
"""
import uuid
from decimal import Decimal
from django.db import models


class Category(models.Model):
    """Product category for grouping."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, max_length=100)
    description = models.TextField(blank=True)
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="children",
    )
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class Product(models.Model):
    """Product (sellable item). Variants hold price/SKU/barcode; stock is in inventory app."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, max_length=200)
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )
    description = models.TextField(blank=True)
    # Minimum stock level for low-stock alerts (applies to primary variant or sum)
    minimum_stock = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class ProductImage(models.Model):
    """Optional multiple images per product."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images",
    )
    image = models.ImageField(upload_to="products/%Y/%m/")
    caption = models.CharField(max_length=200, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_primary = models.BooleanField(default=False)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.product.name} – {self.caption or 'Image'}"


class ProductVariant(models.Model):
    """
    Sellable variant: price, SKU, barcode. One variant per product is typical;
    multiple variants support size/color etc. Stock is tracked per variant via inventory.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="variants",
    )
    name = models.CharField(max_length=100, blank=True)  # e.g. "500g", "Red"
    sku = models.CharField(max_length=80, unique=True, db_index=True)
    barcode = models.CharField(max_length=80, blank=True, db_index=True)
    price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        blank=True,
        help_text="Optional cost for margin/reports",
    )
    expiry_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    # Restaurant/bar: estimated prep time in minutes (e.g. cocktail 2, burger 15)
    preparation_eta_minutes = models.PositiveIntegerField(
        default=0,
        blank=True,
        help_text="Estimated preparation time in minutes (for customer TAT)",
    )
    # Optional discount for menu display (e.g. 10% or fixed amount)
    menu_discount_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0"),
        blank=True,
        help_text="Optional discount % for menu (e.g. 10 for 10% off)",
    )

    class Meta:
        ordering = ["product", "order", "name"]

    def __str__(self):
        if self.name:
            return f"{self.product.name} – {self.name}"
        return f"{self.product.name} ({self.sku})"
