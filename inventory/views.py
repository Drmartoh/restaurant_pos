from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from accounts.permissions import permission_required
from products.models import ProductVariant
from .forms import StockInForm, StockOutForm, StockAdjustForm
from .services import get_current_balance, get_low_stock_variants, record_stock_in, record_stock_out, record_stock_adjustment


@login_required
@permission_required("accounts.can_manage_stock")
def dashboard(request):
    """Inventory dashboard (Admin only)."""
    return render(request, "inventory/dashboard.html")


@login_required
@permission_required("accounts.can_manage_stock")
def low_stock_alerts(request):
    """Low stock alerts list."""
    alerts = get_low_stock_variants()
    return render(request, "inventory/alerts.html", {"alerts": alerts})


@login_required
@permission_required("accounts.can_manage_stock")
def variant_stock(request, variant_id):
    """Stock history for a variant."""
    variant = get_object_or_404(ProductVariant, id=variant_id)
    balance = get_current_balance(variant)
    transactions = variant.stock_transactions.all()[:50]
    return render(
        request,
        "inventory/variant_stock.html",
        {"variant": variant, "balance": balance, "transactions": transactions},
    )


@login_required
@permission_required("accounts.can_manage_stock")
def stock_in(request, variant_id=None):
    """Record stock in (purchase, return). Optional variant_id to pre-select."""
    initial = {}
    if variant_id:
        v = get_object_or_404(ProductVariant, id=variant_id)
        initial["variant"] = v
    if request.method == "POST":
        form = StockInForm(request.POST)
        if form.is_valid():
            variant = form.cleaned_data["variant"]
            quantity = form.cleaned_data["quantity"]
            source = form.cleaned_data["source"]
            notes = form.cleaned_data.get("notes", "")
            try:
                record_stock_in(variant, quantity, source=source, notes=notes, created_by=request.user)
                try:
                    from core.views import log_action
                    log_action(request.user, "stock_in", f"Stock in: +{quantity} for {variant.product.name} ({variant.sku})", link="/inventory/")
                except Exception:
                    pass
                messages.success(request, f"Added {quantity} to {variant}. New balance: {get_current_balance(variant)}.")
                if variant_id:
                    return redirect("inventory:variant_stock", variant_id=variant.id)
                return redirect("inventory:dashboard")
            except ValueError as e:
                messages.error(request, str(e))
    else:
        form = StockInForm(initial=initial)
    return render(request, "inventory/stock_in.html", {"form": form, "title": "Add stock"})


@login_required
@permission_required("accounts.can_manage_stock")
def stock_out(request, variant_id=None):
    """Record stock out (damage, write-off). Optional variant_id to pre-select."""
    initial = {}
    if variant_id:
        v = get_object_or_404(ProductVariant, id=variant_id)
        initial["variant"] = v
    if request.method == "POST":
        form = StockOutForm(request.POST)
        if form.is_valid():
            variant = form.cleaned_data["variant"]
            quantity = form.cleaned_data["quantity"]
            source = form.cleaned_data["source"]
            notes = form.cleaned_data.get("notes", "")
            try:
                record_stock_out(variant, quantity, source=source, notes=notes, created_by=request.user)
                try:
                    from core.views import log_action
                    log_action(request.user, "stock_out", f"Stock out: -{quantity} for {variant.product.name} ({variant.sku})", link="/inventory/")
                except Exception:
                    pass
                messages.success(request, f"Recorded {quantity} out for {variant}. New balance: {get_current_balance(variant)}.")
                if variant_id:
                    return redirect("inventory:variant_stock", variant_id=variant.id)
                return redirect("inventory:dashboard")
            except ValueError as e:
                messages.error(request, str(e))
    else:
        form = StockOutForm(initial=initial)
    return render(request, "inventory/stock_out.html", {"form": form, "title": "Record stock out"})


@login_required
@permission_required("accounts.can_manage_stock")
def stock_adjust(request, variant_id=None):
    """Adjust stock (positive or negative). Optional variant_id to pre-select."""
    initial = {}
    if variant_id:
        v = get_object_or_404(ProductVariant, id=variant_id)
        initial["variant"] = v
    if request.method == "POST":
        form = StockAdjustForm(request.POST)
        if form.is_valid():
            variant = form.cleaned_data["variant"]
            quantity = form.cleaned_data["quantity"]
            notes = form.cleaned_data.get("notes", "")
            try:
                record_stock_adjustment(variant, quantity, notes=notes, created_by=request.user)
                try:
                    from core.views import log_action
                    log_action(request.user, "stock_adjust", f"Stock adjusted: {quantity:+d} for {variant.product.name} ({variant.sku})", link="/inventory/")
                except Exception:
                    pass
                messages.success(request, f"Adjusted stock for {variant}. New balance: {get_current_balance(variant)}.")
                if variant_id:
                    return redirect("inventory:variant_stock", variant_id=variant.id)
                return redirect("inventory:dashboard")
            except ValueError as e:
                messages.error(request, str(e))
    else:
        form = StockAdjustForm(initial=initial)
    return render(request, "inventory/stock_adjust.html", {"form": form, "title": "Adjust stock"})
