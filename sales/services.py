"""
Sales business logic: create sale, add items, complete sale (and deduct stock).
"""
from decimal import Decimal
from django.db import transaction
from django.utils import timezone

from products.models import ProductVariant
from inventory.models import StockTransaction
from inventory.services import get_current_balance, record_stock_out, record_stock_in
from .models import Sale, SaleItem, Order, OrderItem


def _next_receipt_number():
    """Generate next receipt number (e.g. RCP-20250203-0001)."""
    from django.db.models import Max
    today = timezone.now().strftime("%Y%m%d")
    prefix = f"RCP-{today}-"
    last = Sale.objects.filter(receipt_number__startswith=prefix).aggregate(Max("receipt_number"))["receipt_number__max"]
    if last:
        num = int(last.split("-")[-1]) + 1
    else:
        num = 1
    return f"{prefix}{num:04d}"


def create_draft_sale(cashier=None):
    """Create a new draft sale with a unique receipt number."""
    return Sale.objects.create(
        receipt_number=_next_receipt_number(),
        status=Sale.Status.DRAFT,
        cashier=cashier,
    )


def add_item_to_sale(sale: Sale, variant: ProductVariant, quantity: int = 1):
    """
    Add or update line for variant on draft sale. Does not deduct stock.
    """
    if sale.status != Sale.Status.DRAFT:
        raise ValueError("Can only add items to a draft sale.")
    line_total = variant.price * quantity
    item, created = SaleItem.objects.get_or_create(
        sale=sale,
        variant=variant,
        defaults={"quantity": quantity, "unit_price": variant.price, "line_total": line_total},
    )
    if not created:
        item.quantity += quantity
        item.line_total = item.unit_price * item.quantity - item.discount_amount
        item.save(update_fields=["quantity", "line_total"])
    _recompute_sale_totals(sale)
    return item


def update_item_quantity(sale: Sale, item: SaleItem, quantity: int):
    """Update quantity of a sale item. Item must belong to sale."""
    if sale.status != Sale.Status.DRAFT:
        raise ValueError("Can only update items on a draft sale.")
    if item.sale_id != sale.id:
        raise ValueError("Item does not belong to this sale.")
    if quantity <= 0:
        item.delete()
    else:
        item.quantity = quantity
        item.line_total = item.unit_price * quantity - item.discount_amount
        item.save(update_fields=["quantity", "line_total"])
    _recompute_sale_totals(sale)


def remove_item_from_sale(sale: Sale, item: SaleItem):
    """Remove a line from draft sale."""
    if sale.status != Sale.Status.DRAFT:
        raise ValueError("Can only remove items from a draft sale.")
    if item.sale_id != sale.id:
        raise ValueError("Item does not belong to this sale.")
    item.delete()
    _recompute_sale_totals(sale)


def _recompute_sale_totals(sale: Sale, discount_amount=None, tax_rate=None):
    """Recalculate subtotal, tax, total from items. Optionally set discount and tax_rate."""
    items = sale.items.all()
    subtotal = sum(i.line_total for i in items)
    if discount_amount is not None:
        sale.discount_amount = discount_amount
    if tax_rate is not None:
        sale.tax_rate = tax_rate
    sale.subtotal = subtotal
    taxable = subtotal - sale.discount_amount
    sale.tax_amount = (taxable * sale.tax_rate).quantize(Decimal("0.01"))
    sale.total = taxable + sale.tax_amount
    sale.save(update_fields=["subtotal", "discount_amount", "tax_rate", "tax_amount", "total"])


def apply_discount(sale: Sale, amount: Decimal):
    """Apply flat discount to sale (draft only)."""
    if sale.status != Sale.Status.DRAFT:
        raise ValueError("Can only apply discount to a draft sale.")
    sale.discount_amount = amount
    sale.tax_amount = ((sale.subtotal - amount) * sale.tax_rate).quantize(Decimal("0.01"))
    sale.total = sale.subtotal - amount + sale.tax_amount
    sale.save(update_fields=["discount_amount", "tax_amount", "total"])


def apply_tax_rate(sale: Sale, rate: Decimal):
    """Set tax rate (e.g. 0.16 for 16%) and recompute tax and total."""
    if sale.status != Sale.Status.DRAFT:
        raise ValueError("Can only set tax on a draft sale.")
    sale.tax_rate = rate
    _recompute_sale_totals(sale)


def complete_sale(
    sale: Sale,
    payment_method: str = Sale.PaymentMethod.CASH,
    payment_reference: str = "",
):
    """
    Mark sale completed, deduct stock for each item via StockTransaction.
    Fails if any variant has insufficient stock.
    """
    if sale.status != Sale.Status.COMPLETED:
        if sale.status != Sale.Status.DRAFT:
            raise ValueError("Sale is not in draft status.")
        # Check stock
        for item in sale.items.select_related("variant").all():
            balance = get_current_balance(item.variant)
            if balance < item.quantity:
                raise ValueError(
                    f"Insufficient stock for {item.variant}. Available: {balance}, required: {item.quantity}"
                )
        with transaction.atomic():
            for item in sale.items.select_related("variant").all():
                record_stock_out(
                    item.variant,
                    item.quantity,
                    source=StockTransaction.Source.SALE,
                    reference_type="sale",
                    reference_id=str(sale.id),
                    created_by=sale.cashier,
                )
            sale.status = Sale.Status.COMPLETED
            sale.payment_method = payment_method
            sale.payment_reference = payment_reference or ""
            sale.completed_at = timezone.now()
            sale.save(update_fields=["status", "payment_method", "payment_reference", "completed_at"])
    return sale


def void_sale(sale: Sale, voided_by=None):
    """
    Void a completed sale: restore stock (record stock in with source=return) and set status to VOID.
    Admin only. Fails if sale is not COMPLETED.
    """
    if sale.status != Sale.Status.COMPLETED:
        raise ValueError("Only completed sales can be voided.")
    with transaction.atomic():
        for item in sale.items.select_related("variant").all():
            record_stock_in(
                item.variant,
                item.quantity,
                source=StockTransaction.Source.RETURN,
                reference_type="sale_void",
                reference_id=str(sale.id),
                notes=f"Void sale {sale.receipt_number}",
                created_by=voided_by,
            )
        sale.status = Sale.Status.VOID
        sale.save(update_fields=["status"])
    return sale


# ----- Order (customer orders from menu / counter) -----


def _next_order_number():
    """Generate next order number (e.g. ORD-20250203-0001)."""
    from django.db.models import Max
    today = timezone.now().strftime("%Y%m%d")
    prefix = f"ORD-{today}-"
    last = Order.objects.filter(order_number__startswith=prefix).aggregate(
        Max("order_number")
    )["order_number__max"]
    if last:
        num = int(last.split("-")[-1]) + 1
    else:
        num = 1
    return f"{prefix}{num:04d}"


def create_order_from_cart(
    customer_name: str,
    items_list,
    table_number: str = "",
    source: str = Order.Source.MENU_LINK,
    waiter=None,
):
    """
    Create an Order and OrderItems from cart. items_list: list of (variant_id, quantity).
    Sets tat_expected_minutes as max of line ETAs (from variant.preparation_eta_minutes).
    Returns the created Order.
    """
    with transaction.atomic():
        order_number = _next_order_number()
        total = Decimal("0")
        max_eta = 0
        order = Order.objects.create(
            order_number=order_number,
            customer_name=(customer_name or "").strip() or "Walk-in",
            table_number=(table_number or "").strip(),
            waiter=waiter,
            source=source,
            total=Decimal("0"),
            tat_expected_minutes=0,
        )
        for variant_id, qty in items_list:
            if qty <= 0:
                continue
            variant = ProductVariant.objects.get(pk=variant_id)
            eta = getattr(variant, "preparation_eta_minutes", 0) or 0
            unit_price = variant.price
            discount_pct = getattr(variant, "menu_discount_percent", None) or Decimal("0")
            if discount_pct and discount_pct > 0:
                unit_price = (variant.price * (100 - discount_pct) / 100).quantize(Decimal("0.01"))
            line_total = unit_price * qty
            total += line_total
            if eta > max_eta:
                max_eta = eta
            OrderItem.objects.create(
                order=order,
                variant=variant,
                quantity=qty,
                unit_price=unit_price,
                line_total=line_total,
                eta_minutes=eta,
            )
        order.total = total
        order.tat_expected_minutes = max_eta
        order.save(update_fields=["total", "tat_expected_minutes"])
    return order


def complete_order_to_sale(
    order: Order,
    payment_method: str = Sale.PaymentMethod.CASH,
    payment_reference: str = "",
    cashier=None,
):
    """
    Create a Sale from an Order, deduct stock, link Order.sale, set order status to SERVED.
    Fails if order already has a sale or insufficient stock.
    """
    if order.sale_id:
        raise ValueError("Order already has a linked sale.")
    if order.status == Order.Status.CANCELLED:
        raise ValueError("Cannot complete a cancelled order.")
    with transaction.atomic():
        sale = Sale.objects.create(
            receipt_number=_next_receipt_number(),
            status=Sale.Status.DRAFT,
            subtotal=order.total,
            discount_amount=Decimal("0"),
            tax_amount=Decimal("0"),
            total=order.total,
            tax_rate=Decimal("0"),
            cashier=cashier,
        )
        for oi in order.items.select_related("variant").all():
            balance = get_current_balance(oi.variant)
            if balance < oi.quantity:
                raise ValueError(
                    f"Insufficient stock for {oi.variant}. Available: {balance}, required: {oi.quantity}"
                )
            SaleItem.objects.create(
                sale=sale,
                variant=oi.variant,
                quantity=oi.quantity,
                unit_price=oi.unit_price,
                line_total=oi.line_total,
            )
        for oi in order.items.select_related("variant").all():
            record_stock_out(
                oi.variant,
                oi.quantity,
                source=StockTransaction.Source.SALE,
                reference_type="sale",
                reference_id=str(sale.id),
                created_by=cashier,
            )
        sale.status = Sale.Status.COMPLETED
        sale.payment_method = payment_method
        sale.payment_reference = payment_reference or ""
        sale.completed_at = timezone.now()
        sale.save(update_fields=["status", "payment_method", "payment_reference", "completed_at"])
        order.sale = sale
        order.status = Order.Status.SERVED
        order.served_at = timezone.now()
        order.save(update_fields=["sale", "status", "served_at"])
    return sale
