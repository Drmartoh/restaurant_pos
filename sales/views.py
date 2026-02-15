"""
POS views: HTMX endpoints for cart, complete sale, receipt.
"""
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from accounts.permissions import admin_required, permission_required
from products.models import ProductVariant
from .models import Sale, SaleItem, Order
from .services import (
    add_item_to_sale,
    create_draft_sale,
    update_item_quantity,
    remove_item_from_sale,
    complete_sale as complete_sale_service,
    complete_order_to_sale,
    apply_discount as apply_discount_service,
    void_sale as void_sale_service,
)


@login_required
@permission_required("accounts.can_sell")
def pos(request):
    """Main POS screen: barcode scan, keyboard, touch. HTMX for cart updates."""
    # Get or create current draft sale (stored in session)
    sale_id = request.session.get("current_sale_id")
    if sale_id:
        sale = Sale.objects.filter(id=sale_id, status=Sale.Status.DRAFT).first()
        if not sale:
            sale = None
            request.session.pop("current_sale_id", None)
    else:
        sale = None
    if not sale:
        sale = create_draft_sale(cashier=request.user)
        request.session["current_sale_id"] = str(sale.id)
    variants = ProductVariant.objects.filter(is_active=True).select_related("product")[:200]
    return render(request, "sales/pos.html", {"sale": sale, "variants_sample": variants})


@login_required
@permission_required("accounts.can_sell")
@require_POST
def cart_add(request):
    """HTMX: add variant to cart (by variant_id or barcode)."""
    sale_id = request.session.get("current_sale_id")
    if not sale_id:
        return HttpResponseBadRequest("No active sale")
    sale = get_object_or_404(Sale, id=sale_id, status=Sale.Status.DRAFT)
    variant_id = request.POST.get("variant_id")
    barcode = request.POST.get("barcode", "").strip()
    quantity = int(request.POST.get("quantity", 1))
    if variant_id:
        variant = get_object_or_404(ProductVariant, id=variant_id, is_active=True)
    elif barcode:
        variant = ProductVariant.objects.filter(barcode=barcode, is_active=True).first()
        if not variant:
            return HttpResponseBadRequest("Product not found for barcode")
    else:
        return HttpResponseBadRequest("Provide variant_id or barcode")
    try:
        add_item_to_sale(sale, variant, quantity)
    except ValueError as e:
        return HttpResponseBadRequest(str(e))
    sale.refresh_from_db()
    context = {"sale": sale}
    return render(request, "sales/partials/cart_items.html", context)


@login_required
@permission_required("accounts.can_sell")
@require_POST
def cart_update(request, item_id):
    """HTMX: update quantity of cart item."""
    sale_id = request.session.get("current_sale_id")
    if not sale_id:
        return HttpResponseBadRequest("No active sale")
    sale = get_object_or_404(Sale, id=sale_id, status=Sale.Status.DRAFT)
    item = get_object_or_404(SaleItem, id=item_id, sale=sale)
    quantity = int(request.POST.get("quantity", 1))
    if quantity <= 0:
        item.delete()
        sale.refresh_from_db()
        return render(request, "sales/partials/cart_items.html", {"sale": sale})
    try:
        update_item_quantity(sale, item, quantity)
    except ValueError:
        return HttpResponseBadRequest("Invalid quantity")
    sale.refresh_from_db()
    return render(request, "sales/partials/cart_items.html", {"sale": sale})


@login_required
@require_POST
def cart_remove(request, item_id):
    """HTMX: remove item from cart."""
    sale_id = request.session.get("current_sale_id")
    if not sale_id:
        return HttpResponseBadRequest("No active sale")
    sale = get_object_or_404(Sale, id=sale_id, status=Sale.Status.DRAFT)
    item = get_object_or_404(SaleItem, id=item_id, sale=sale)
    remove_item_from_sale(sale, item)
    sale.refresh_from_db()
    return render(request, "sales/partials/cart_items.html", {"sale": sale})


@login_required
@permission_required("accounts.can_sell")
@require_GET
def cart_totals(request):
    """HTMX: return only totals block (subtotal, tax, total)."""
    sale_id = request.session.get("current_sale_id")
    if not sale_id:
        return HttpResponseBadRequest("No active sale")
    sale = Sale.objects.filter(id=sale_id, status=Sale.Status.DRAFT).first()
    if not sale:
        return HttpResponseBadRequest("Sale not found")
    return render(request, "sales/partials/cart_totals.html", {"sale": sale})


@login_required
@permission_required("accounts.can_sell")
@require_POST
def apply_discount(request):
    """HTMX: apply discount amount to current sale; returns cart_totals partial."""
    sale_id = request.session.get("current_sale_id")
    if not sale_id:
        return HttpResponseBadRequest("No active sale")
    sale = get_object_or_404(Sale, id=sale_id, status=Sale.Status.DRAFT)
    try:
        amount = Decimal(request.POST.get("discount_amount", "0").strip() or "0")
    except Exception:
        amount = Decimal("0")
    if amount < 0:
        amount = Decimal("0")
    try:
        apply_discount_service(sale, amount)
    except ValueError:
        pass
    sale.refresh_from_db()
    return render(request, "sales/partials/cart_totals.html", {"sale": sale})


@login_required
@permission_required("accounts.can_sell")
@require_POST
def complete_sale(request):
    """Complete sale (payment method), then redirect to receipt or new sale."""
    sale_id = request.session.get("current_sale_id")
    if not sale_id:
        return HttpResponseBadRequest("No active sale")
    sale = get_object_or_404(Sale, id=sale_id, status=Sale.Status.DRAFT)
    if not sale.items.exists():
        return HttpResponseBadRequest("Cart is empty")
    payment_method = request.POST.get("payment_method", Sale.PaymentMethod.CASH)
    payment_reference = request.POST.get("payment_reference", "")
    try:
        complete_sale_service(sale, payment_method=payment_method, payment_reference=payment_reference)
    except ValueError as e:
        return HttpResponseBadRequest(str(e))
    try:
        from core.views import log_action
        log_action(request.user, "sale_completed", f"Sale {sale.receipt_number} completed – {sale.total}", link="/sales/")
    except Exception:
        pass
    request.session.pop("current_sale_id", None)
    from django.shortcuts import redirect
    return redirect("sales:receipt", sale_id=sale.id)


@login_required
@permission_required("accounts.can_sell")
def receipt(request, sale_id):
    """Printable receipt for a completed sale."""
    from core.models import get_restaurant
    sale = get_object_or_404(Sale, id=sale_id)
    return render(request, "sales/receipt.html", {"sale": sale, "user": request.user, "restaurant": get_restaurant()})


@login_required
@permission_required("accounts.can_sell")
def sale_list(request):
    """Sales history (completed and void). Optional date range filter."""
    from datetime import datetime
    qs = Sale.objects.filter(status__in=(Sale.Status.COMPLETED, Sale.Status.VOID)).select_related("cashier").order_by("-created_at")
    from_date = request.GET.get("from_date", "").strip()
    to_date = request.GET.get("to_date", "").strip()
    if from_date:
        try:
            start = datetime.strptime(from_date, "%Y-%m-%d")
            from django.utils import timezone
            start = timezone.make_aware(start)
            qs = qs.filter(completed_at__gte=start)
        except ValueError:
            pass
    if to_date:
        try:
            end = datetime.strptime(to_date + " 23:59:59", "%Y-%m-%d %H:%M:%S")
            from django.utils import timezone
            end = timezone.make_aware(end)
            qs = qs.filter(completed_at__lte=end)
        except ValueError:
            pass
    sales = qs[:200]
    return render(request, "sales/sale_list.html", {"sales": sales, "from_date": from_date, "to_date": to_date})


@login_required
@admin_required()
@require_POST
def sale_void(request, sale_id):
    """Void a completed sale (restore stock). Admin only."""
    sale = get_object_or_404(Sale, id=sale_id)
    if sale.status != Sale.Status.COMPLETED:
        messages.error(request, "Only completed sales can be voided.")
        return redirect("sales:list")
    try:
        void_sale_service(sale, voided_by=request.user)
        messages.success(request, f"Sale {sale.receipt_number} voided. Stock restored.")
    except ValueError as e:
        messages.error(request, str(e))
    return redirect("sales:list")


# ----- Staff: Customer orders (from menu link) -----


@login_required
@permission_required("accounts.can_sell")
def order_list(request):
    """List orders; filter by status."""
    status_filter = request.GET.get("status", "").strip()
    qs = Order.objects.all().select_related("waiter").prefetch_related("items").order_by("-created_at")
    if status_filter and status_filter in dict(Order.Status.choices):
        qs = qs.filter(status=status_filter)
    orders = qs[:100]
    return render(request, "sales/order_list.html", {
        "orders": orders,
        "status_filter": status_filter,
        "order_status_choices": Order.Status.choices,
    })


@login_required
@permission_required("accounts.can_sell")
def order_detail(request, order_id):
    """Order detail: customer, items, total, TAT, waiter, status, actions."""
    order = get_object_or_404(Order.objects.prefetch_related("items__variant"), id=order_id)
    from accounts.models import User
    waiters = User.objects.filter(is_active=True).order_by("username")
    return render(request, "sales/order_detail.html", {
        "order": order,
        "waiters": waiters,
        "order_status_choices": Order.Status.choices,
    })


@login_required
@permission_required("accounts.can_sell")
@require_POST
def order_status(request, order_id):
    """Update order status (pending -> preparing -> ready -> served)."""
    order = get_object_or_404(Order, id=order_id)
    new_status = request.POST.get("status", "").strip()
    if new_status in dict(Order.Status.choices):
        order.status = new_status
        order.save(update_fields=["status"])
        messages.success(request, f"Order {order.order_number} set to {order.get_status_display()}.")
    return redirect("sales:order_detail", order_id=order_id)


@login_required
@permission_required("accounts.can_sell")
@require_POST
def order_assign_waiter(request, order_id):
    """Assign waiter to order."""
    order = get_object_or_404(Order, id=order_id)
    waiter_id = request.POST.get("waiter_id")
    if waiter_id:
        from accounts.models import User
        waiter = User.objects.filter(pk=waiter_id, is_active=True).first()
        if waiter:
            order.waiter = waiter
            order.save(update_fields=["waiter"])
            messages.success(request, f"Waiter set to {waiter.get_full_name() or waiter.username}.")
    else:
        order.waiter = None
        order.save(update_fields=["waiter"])
        messages.success(request, "Waiter cleared.")
    return redirect("sales:order_detail", order_id=order_id)


@login_required
@permission_required("accounts.can_sell")
@require_POST
def order_complete_to_sale(request, order_id):
    """Complete order to sale (create Sale, deduct stock, link order)."""
    order = get_object_or_404(Order, id=order_id)
    if order.sale_id:
        messages.info(request, "Order already paid.")
        return redirect("sales:order_detail", order_id=order_id)
    payment_method = request.POST.get("payment_method", Sale.PaymentMethod.CASH)
    payment_reference = request.POST.get("payment_reference", "")
    try:
        complete_order_to_sale(order, payment_method=payment_method, payment_reference=payment_reference, cashier=request.user)
        try:
            from core.views import log_action
            log_action(request.user, "order_completed", f"Order {order.order_number} completed to sale", link="/sales/orders/")
        except Exception:
            pass
        messages.success(request, f"Order {order.order_number} completed. Sale created.")
        return redirect("sales:receipt", sale_id=order.sale_id)
    except ValueError as e:
        messages.error(request, str(e))
    return redirect("sales:order_detail", order_id=order_id)
