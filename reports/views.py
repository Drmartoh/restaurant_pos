"""
Reports: daily sales, monthly summary, stock valuation, fast/slow moving.
"""
from datetime import date, datetime, timedelta
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from accounts.permissions import permission_required
from django.db.models import Sum, Count
from django.shortcuts import render
from django.utils import timezone

from sales.models import Sale, SaleItem
from inventory.services import get_current_balance
from products.models import ProductVariant


@login_required
@permission_required("accounts.can_view_reports")
def dashboard(request):
    """Reports dashboard with links to each report."""
    return render(request, "reports/dashboard.html")


@login_required
@permission_required("accounts.can_view_reports")
def daily_sales(request):
    """Daily sales for a given date (default today)."""
    day = request.GET.get("date")
    if day:
        try:
            target = date.fromisoformat(day)
        except ValueError:
            target = timezone.now().date()
    else:
        target = timezone.now().date()
    start = timezone.make_aware(datetime.combine(target, datetime.min.time()))
    end = start + timedelta(days=1)
    sales = Sale.objects.filter(
        status=Sale.Status.COMPLETED,
        completed_at__gte=start,
        completed_at__lt=end,
    ).order_by("completed_at")
    total = sales.aggregate(Sum("total"))["total__sum"] or Decimal("0")
    count = sales.count()
    return render(
        request,
        "reports/daily_sales.html",
        {"date": target, "sales": sales, "total": total, "count": count},
    )


@login_required
@permission_required("accounts.can_view_reports")
def monthly_summary(request):
    """Monthly summary: total sales, count, by payment method."""
    year = request.GET.get("year", timezone.now().year)
    month = request.GET.get("month", timezone.now().month)
    try:
        year, month = int(year), int(month)
        start = datetime(year, month, 1, tzinfo=timezone.get_current_timezone())
        if month == 12:
            end = datetime(year + 1, 1, 1, tzinfo=timezone.get_current_timezone())
        else:
            end = datetime(year, month + 1, 1, tzinfo=timezone.get_current_timezone())
    except (ValueError, TypeError):
        start = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=32)
        end = end.replace(day=1)
        year, month = start.year, start.month
    sales = Sale.objects.filter(
        status=Sale.Status.COMPLETED,
        completed_at__gte=start,
        completed_at__lt=end,
    )
    total = sales.aggregate(Sum("total"))["total__sum"] or Decimal("0")
    payment_labels = dict(Sale.PaymentMethod.choices)
    raw = sales.values("payment_method").annotate(
        total=Sum("total"),
        count=Count("id"),
    ).order_by("-total")
    by_payment = [
        {
            "payment_method": r["payment_method"],
            "payment_label": payment_labels.get(r["payment_method"], r["payment_method"]),
            "total": r["total"],
            "count": r["count"],
        }
        for r in raw
    ]
    return render(
        request,
        "reports/monthly_summary.html",
        {
            "year": year,
            "month": month,
            "total": total,
            "count": sales.count(),
            "by_payment": by_payment,
        },
    )


@login_required
@permission_required("accounts.can_view_reports")
def stock_valuation(request):
    """Stock valuation: sum of (current balance * cost) per variant."""
    variants = ProductVariant.objects.filter(is_active=True).select_related("product")
    total_value = Decimal("0")
    rows = []
    for v in variants:
        balance = get_current_balance(v)
        if balance > 0:
            value = v.cost * balance
            total_value += value
            rows.append({"variant": v, "balance": balance, "value": value})
    return render(
        request,
        "reports/stock_valuation.html",
        {"rows": rows, "total_value": total_value},
    )


@login_required
@permission_required("accounts.can_view_reports")
def moving_items(request):
    """Fast vs slow moving: by quantity sold in last 30 days."""
    since = timezone.now() - timedelta(days=30)
    qty_sold = (
        SaleItem.objects.filter(sale__status=Sale.Status.COMPLETED, sale__completed_at__gte=since)
        .values("variant")
        .annotate(total_qty=Sum("quantity"))
        .order_by("-total_qty")
    )
    qty_sold_list = list(qty_sold)
    variant_ids = [x["variant"] for x in qty_sold_list]
    variant_map = {v.id: v for v in ProductVariant.objects.filter(id__in=variant_ids).select_related("product")}
    fast = [(variant_map[x["variant"]], x["total_qty"]) for x in qty_sold_list[:20] if x["variant"] in variant_map]
    slow = [(variant_map[x["variant"]], x["total_qty"]) for x in qty_sold_list[-20:] if x["variant"] in variant_map]
    return render(
        request,
        "reports/moving_items.html",
        {"fast": fast, "slow": slow, "days": 30},
    )
