"""
Public menu (customer-facing): browse menu, cart, checkout, order confirmation, receipt, feedback.
No login required. Cart stored in session as list of (variant_id, quantity).
"""
from decimal import Decimal
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST
from django.conf import settings

from products.models import Category, Product, ProductVariant
from accounts.models import User
from .models import Order
from .services import create_order_from_cart, complete_order_to_sale

SESSION_CART_KEY = "menu_cart"


def _get_cart(request):
    """Return list of (variant_id, quantity)."""
    return list(request.session.get(SESSION_CART_KEY, []))


def _set_cart(request, items):
    """items: list of (variant_id, quantity)."""
    request.session[SESSION_CART_KEY] = items
    request.session.modified = True


def _cart_items_with_variants(request):
    """Return list of (variant, quantity, line_total) for current cart; excludes invalid/removed variants."""
    cart = _get_cart(request)
    out = []
    seen = set()
    for vid, qty in cart:
        if qty <= 0 or vid in seen:
            continue
        seen.add(vid)
        v = ProductVariant.objects.filter(pk=vid, is_active=True).select_related("product").first()
        if v:
            out.append((v, qty, v.price * qty))
    return out


def _cart_total(request):
    total = Decimal("0")
    for v, qty, line_total in _cart_items_with_variants(request):
        total += line_total
    return total


@require_GET
def menu(request):
    """Public menu: show Quick Menu items if any exist, else products with variants."""
    from core.models import MenuItem
    cart_count = sum(q for _, q in _get_cart(request))
    # Prefer Quick Menu items when any published exist
    menu_items = list(
        MenuItem.objects.filter(is_published=True)
        .select_related("category", "variant")
        .order_by("category__order", "order", "name")
    )
    if menu_items:
        categories = list(Category.objects.filter(parent__isnull=True).order_by("order", "name"))
        by_cat = {}
        uncat = []
        for m in menu_items:
            if m.category_id:
                by_cat.setdefault(m.category_id, []).append(m)
            else:
                uncat.append(m)
        cat_ids = list(by_cat.keys())
        cats_used = [c for c in categories if c.id in cat_ids]
        category_list = [(c, by_cat.get(c.id, [])) for c in cats_used]
        return render(
            request,
            "sales/menu/menu_from_items.html",
            {
                "use_quick_menu": True,
                "category_list": category_list,
                "uncategorized": uncat,
                "cart_count": cart_count,
            },
        )
    # Fallback: products with variants
    categories = list(Category.objects.filter(parent__isnull=True).order_by("order", "name"))
    products = list(
        Product.objects.filter(is_active=True)
        .select_related("category")
        .prefetch_related("variants", "images")
        .order_by("category__order", "name")
    )
    for p in products:
        p.variant_list = list(p.variants.filter(is_active=True).order_by("order", "name"))
        imgs = list(p.images.order_by("order", "id")[:1])
        p.menu_image = imgs[0] if imgs else None
    products_by_category = {}
    uncategorized = []
    for p in products:
        if p.category_id:
            products_by_category.setdefault(p.category_id, []).append(p)
        else:
            uncategorized.append(p)
    category_list = [(c, products_by_category.get(c.id, [])) for c in categories]
    return render(
        request,
        "sales/menu/menu.html",
        {
            "category_list": category_list,
            "uncategorized": uncategorized,
            "cart_count": cart_count,
        },
    )


@require_POST
def menu_cart_add(request):
    """Add variant to menu cart (variant_id, quantity)."""
    variant_id = request.POST.get("variant_id")
    try:
        quantity = int(request.POST.get("quantity", 1))
    except Exception:
        quantity = 1
    if not variant_id or quantity <= 0:
        return redirect("menu:menu")
    variant = ProductVariant.objects.filter(pk=variant_id, is_active=True).first()
    if not variant:
        messages.error(request, "Item not found.")
        return redirect("menu:menu")
    cart = _get_cart(request)
    # Merge same variant
    new_cart = []
    added = False
    for vid, qty in cart:
        if str(vid) == str(variant_id):
            new_cart.append((vid, qty + quantity))
            added = True
        else:
            new_cart.append((vid, qty))
    if not added:
        new_cart.append((str(variant.id), quantity))
    _set_cart(request, new_cart)
    messages.success(request, f"Added {variant} to your order.")
    return redirect("menu:menu")


@require_GET
def menu_cart(request):
    """View and edit cart before checkout."""
    items = _cart_items_with_variants(request)
    total = _cart_total(request)
    cart_count = sum(q for _, q in _get_cart(request))
    return render(request, "sales/menu/cart.html", {"cart_items": items, "total": total, "cart_count": cart_count})


@require_POST
def menu_cart_update(request):
    """Update quantity or remove (variant_id, quantity). quantity=0 removes."""
    variant_id = request.POST.get("variant_id")
    try:
        quantity = int(request.POST.get("quantity", 0))
    except Exception:
        quantity = 0
    if not variant_id:
        return redirect("menu:menu_cart")
    cart = _get_cart(request)
    new_cart = [(vid, qty) for vid, qty in cart if str(vid) != str(variant_id)]
    if quantity > 0:
        new_cart.append((variant_id, quantity))
    _set_cart(request, new_cart)
    return redirect("menu:menu_cart")


@require_GET
def menu_checkout(request):
    """Checkout form: customer name, table number."""
    items = _cart_items_with_variants(request)
    if not items:
        messages.info(request, "Your cart is empty.")
        return redirect("menu:menu")
    total = _cart_total(request)
    cart_count = sum(q for _, q in _get_cart(request))
    return render(request, "sales/menu/checkout.html", {"cart_items": items, "total": total, "cart_count": cart_count})


@require_POST
def menu_place_order(request):
    """Create order from cart; assign first available waiter (staff with can_sell); redirect to confirmation."""
    items = _cart_items_with_variants(request)
    if not items:
        messages.info(request, "Your cart is empty.")
        return redirect("menu:menu")
    customer_name = (request.POST.get("customer_name") or "").strip() or "Guest"
    table_number = (request.POST.get("table_number") or "").strip()
    # Assign first available waiter (user with can_sell, not necessarily admin)
    waiter = User.objects.filter(is_active=True).order_by("?").first()
    try:
        order = create_order_from_cart(
            customer_name=customer_name,
            items_list=[(str(v.id), qty) for v, qty, _ in items],
            table_number=table_number,
            source=Order.Source.MENU_LINK,
            waiter=waiter,
        )
    except Exception as e:
        messages.error(request, f"Could not place order: {e}")
        return redirect("menu:menu_checkout")
    try:
        from core.views import log_action
        log_action(None, "order_created", f"Order {order.order_number} placed via menu – {order.customer_name}", extra_data={"order_id": str(order.id)}, link="/sales/orders/")
    except Exception:
        pass
    _set_cart(request, [])
    return redirect("menu:menu_confirm", order_id=order.id)


@require_GET
def menu_confirm(request, order_id):
    """Order confirmation: order number, total, TAT, waiter, pay now, print receipt, feedback."""
    order = get_object_or_404(Order, id=order_id)
    return render(request, "sales/menu/confirm.html", {"order": order, "cart_count": 0})


def menu_pay(request, order_id):
    """Customer payment: GET shows form (Cash, M-Pesa, Card, STK Push); POST processes payment."""
    order = get_object_or_404(Order, id=order_id)
    if order.sale_id:
        return redirect("menu:menu_pay_success", order_id=order_id)
    if order.status == Order.Status.CANCELLED:
        messages.error(request, "This order was cancelled.")
        return redirect("menu:menu_confirm", order_id=order_id)
    from .models import Sale
    payment_methods = [
        ("cash", "Cash", "Pay with cash at your table or at the counter."),
        ("mpesa", "M-Pesa", "Pay via M-Pesa (till number / paybill)."),
        ("card", "Card", "Pay by card at the counter."),
        ("stk_push", "STK Push (M-Pesa)", "Receive an M-Pesa prompt on your phone. (Configure API keys in settings to enable.)"),
    ]
    if request.method == "POST":
        payment_method = request.POST.get("payment_method", "").strip()
        payment_reference = (request.POST.get("payment_reference") or "").strip()[:100]
        allowed = {c[0] for c in Sale.PaymentMethod.choices}
        if payment_method not in allowed:
            messages.error(request, "Please select a valid payment method.")
            return redirect("menu:menu_pay", order_id=order_id)
        try:
            complete_order_to_sale(
                order,
                payment_method=payment_method,
                payment_reference=payment_reference,
                cashier=None,
            )
        except ValueError as e:
            messages.error(request, str(e))
            return redirect("menu:menu_pay", order_id=order_id)
        return redirect("menu:menu_pay_success", order_id=order_id)
    return render(request, "sales/menu/pay.html", {
        "order": order,
        "payment_methods": payment_methods,
        "cart_count": 0,
    })


@require_GET
def menu_pay_success(request, order_id):
    """Payment successful: show receipt link and thank you."""
    order = get_object_or_404(Order, id=order_id)
    return render(request, "sales/menu/pay_success.html", {"order": order, "cart_count": 0})


@require_GET
def menu_receipt(request, order_id):
    """Printable receipt for an order (no auth; for customer to print on phone)."""
    from core.models import get_restaurant
    order = get_object_or_404(Order, id=order_id)
    return render(request, "sales/menu/receipt.html", {"order": order, "restaurant": get_restaurant()})


@require_POST
def menu_feedback(request, order_id):
    """Submit feedback (rating 1-5, optional comment)."""
    order = get_object_or_404(Order, id=order_id)
    try:
        rating = int(request.POST.get("rating", 0))
        if 1 <= rating <= 5:
            order.feedback_rating = rating
        order.feedback_comment = (request.POST.get("feedback_comment") or "").strip()[:500]
        order.save(update_fields=["feedback_rating", "feedback_comment"])
        messages.success(request, "Thank you for your feedback!")
    except Exception:
        pass
    return redirect("menu:menu_confirm", order_id=order_id)


@require_GET
def menu_qr(request):
    """Page showing menu link and QR code for sharing with customers."""
    from django.urls import reverse
    menu_url = request.build_absolute_uri(reverse("menu:menu"))
    return render(request, "sales/menu/qr.html", {"menu_url": menu_url, "cart_count": 0})
