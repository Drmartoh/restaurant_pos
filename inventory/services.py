"""
Inventory business logic. All stock changes MUST go through these functions.
Never update stock directly on ProductVariant or anywhere else.
"""
from django.db import transaction
from products.models import ProductVariant
from .models import StockTransaction


def get_current_balance(variant: ProductVariant) -> int:
    """
    Current stock for a variant: balance_after of the latest transaction, or 0.
    """
    latest = (
        StockTransaction.objects.filter(variant=variant)
        .order_by("-created_at")
        .values_list("balance_after", flat=True)
        .first()
    )
    return latest if latest is not None else 0


def get_balances_for_variants(variant_ids):
    """
    Return dict variant_id -> current balance for many variants in one query.
    """
    from django.db.models import OuterRef, Subquery
    latest = (
        StockTransaction.objects.filter(variant_id=OuterRef("pk"))
        .order_by("-created_at")
        .values("balance_after")[:1]
    )
    qs = ProductVariant.objects.filter(id__in=variant_ids).annotate(
        _balance=Subquery(latest)
    )
    return {v.id: (v._balance if v._balance is not None else 0) for v in qs}


def _apply_transaction(
    variant: ProductVariant,
    transaction_type: str,
    quantity: int,
    source: str,
    reference_type: str = "",
    reference_id: str = "",
    notes: str = "",
    created_by=None,
):
    """
    Create one StockTransaction and set balance_after. Used by record_* functions.
    """
    assert transaction_type in ("in", "out", "adjustment")
    assert quantity > 0, "Quantity must be positive; direction is from transaction_type."
    current = get_current_balance(variant)
    if transaction_type == "in":
        new_balance = current + quantity
    else:  # out or adjustment (we treat adjustment as explicit set; here we use as delta)
        new_balance = current - quantity
    if new_balance < 0:
        raise ValueError(f"Insufficient stock for {variant}. Current: {current}, requested: {quantity}")
    with transaction.atomic():
        t = StockTransaction.objects.create(
            variant=variant,
            transaction_type=transaction_type,
            source=source,
            quantity=quantity,
            balance_after=new_balance,
            reference_type=reference_type,
            reference_id=reference_id,
            notes=notes,
            created_by=created_by,
        )
    return t


def record_stock_in(
    variant: ProductVariant,
    quantity: int,
    source: str = StockTransaction.Source.PURCHASE,
    reference_type: str = "",
    reference_id: str = "",
    notes: str = "",
    created_by=None,
):
    """Record stock coming in (purchase, return, etc.)."""
    return _apply_transaction(
        variant,
        "in",
        quantity,
        source,
        reference_type=reference_type,
        reference_id=reference_id,
        notes=notes,
        created_by=created_by,
    )


def record_stock_out(
    variant: ProductVariant,
    quantity: int,
    source: str = StockTransaction.Source.SALE,
    reference_type: str = "",
    reference_id: str = "",
    notes: str = "",
    created_by=None,
):
    """Record stock going out (sale, damage, etc.). Fails if insufficient stock."""
    return _apply_transaction(
        variant,
        "out",
        quantity,
        source,
        reference_type=reference_type,
        reference_id=reference_id,
        notes=notes,
        created_by=created_by,
    )


def record_stock_adjustment(
    variant: ProductVariant,
    quantity: int,
    source: str = StockTransaction.Source.ADJUSTMENT,
    notes: str = "",
    created_by=None,
):
    """
    Adjust stock by quantity. Positive = add, negative = subtract.
    Implemented as one IN or one OUT transaction.
    """
    if quantity > 0:
        return _apply_transaction(
            variant,
            "in",
            quantity,
            source,
            notes=notes,
            created_by=created_by,
        )
    elif quantity < 0:
        return _apply_transaction(
            variant,
            "out",
            -quantity,
            source,
            notes=notes,
            created_by=created_by,
        )
    raise ValueError("Quantity must not be zero.")


def get_low_stock_variants():
    """
    Variants whose current balance is at or below product's minimum_stock.
    Returns list of (variant, balance, minimum_stock).
    """
    from django.db.models import OuterRef, Subquery
    latest = (
        StockTransaction.objects.filter(variant=OuterRef("pk"))
        .order_by("-created_at")
        .values("balance_after")[:1]
    )
    from products.models import Product
    variants = ProductVariant.objects.filter(
        is_active=True,
        product__is_active=True,
    ).select_related("product").annotate(
        _balance=Subquery(latest)
    )
    result = []
    for v in variants:
        balance = v._balance if v._balance is not None else 0
        min_stock = v.product.minimum_stock
        if balance <= min_stock and min_stock > 0:
            result.append((v, balance, min_stock))
    return result
