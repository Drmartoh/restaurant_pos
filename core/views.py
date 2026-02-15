"""Core views: restaurant settings (admin), activity logs (admin), waiter portal."""
from datetime import datetime, timedelta
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.db.models import Sum, Count
from django.db.models.functions import TruncDate, TruncMonth

from decimal import Decimal

from accounts.permissions import admin_required
from accounts.models import User
from sales.models import Order, Sale
from .models import RestaurantSettings, ActivityLog, ServiceSuggestion, MenuItem, Notification, get_restaurant
from .menu_item_services import create_menu_item, update_menu_item


def log_action(user, action, message, extra_data=None, link=""):
    """Create an activity log entry and notify all admins."""
    ActivityLog.objects.create(
        user=user,
        action=action,
        message=message,
        extra_data=extra_data or {},
    )
    # Notify every admin
    admin_users = User.objects.filter(role=User.Role.ADMIN)
    notification_link = link or "/core/logs/"
    for admin_user in admin_users:
        Notification.objects.create(
            recipient=admin_user,
            message=message,
            link=notification_link,
            action_type=action,
            read=False,
        )


# ----- Dashboard (overview for staff) -----


@login_required
def dashboard(request):
    """Quick overview: today's sales, recent orders, low stock count."""
    from sales.models import Sale, Order
    from inventory.services import get_low_stock_variants
    today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    today_sales = Sale.objects.filter(status=Sale.Status.COMPLETED, completed_at__gte=today_start)
    today_stats = today_sales.aggregate(total=Sum("total"), count=Count("id"))
    recent_orders = Order.objects.all().select_related("waiter").order_by("-created_at")[:8]
    low_stock = get_low_stock_variants()
    return render(request, "core/dashboard.html", {
        "today_total": today_stats["total"] or 0,
        "today_count": today_stats["count"] or 0,
        "recent_orders": recent_orders,
        "low_stock_count": len(low_stock),
    })


# ----- Restaurant settings (Admin only) -----


@login_required
@admin_required()
def restaurant_settings(request):
    """Edit restaurant name, phone, logo, etc. (Admin only)."""
    obj = get_restaurant()
    if request.method == "POST":
        obj.name = request.POST.get("name", "").strip() or obj.name
        obj.phone = request.POST.get("phone", "").strip()
        obj.email = request.POST.get("email", "").strip()
        obj.address = request.POST.get("address", "").strip()
        obj.tagline = request.POST.get("tagline", "").strip()
        obj.terms_of_use = request.POST.get("terms_of_use", "").strip()
        if request.FILES.get("logo"):
            obj.logo = request.FILES["logo"]
        if request.FILES.get("favicon"):
            obj.favicon = request.FILES["favicon"]
        obj.save()
        log_action(request.user, "restaurant_updated", f"Updated restaurant settings: {obj.name}", link="/core/settings/restaurant/")
        messages.success(request, "Restaurant settings saved.")
        return redirect("core:restaurant_settings")
    return render(request, "core/restaurant_settings.html", {"restaurant": obj})


# ----- Activity logs (Admin only) -----


@login_required
@admin_required()
def activity_log_list(request):
    """List activity logs with optional filter (Admin only)."""
    qs = ActivityLog.objects.all().select_related("user").order_by("-created_at")
    action_filter = request.GET.get("action", "").strip()
    if action_filter:
        qs = qs.filter(action=action_filter)
    logs = qs[:300]
    actions = list(ActivityLog.objects.values_list("action", flat=True).distinct().order_by("action"))
    return render(request, "core/activity_log_list.html", {"logs": logs, "actions": actions, "action_filter": action_filter})


# ----- Notifications (Admin only) -----


@login_required
@admin_required()
def notification_list(request):
    """List all notifications for the current admin (Admin only)."""
    notifications = Notification.objects.filter(recipient=request.user).order_by("-created_at")[:200]
    return render(request, "core/notification_list.html", {"notifications": notifications})


@login_required
@admin_required()
@require_POST
def mark_notification_read(request, pk):
    """Mark a single notification as read (Admin only)."""
    Notification.objects.filter(recipient=request.user, pk=pk).update(read=True)
    return redirect(request.META.get("HTTP_REFERER", "/core/notifications/"))


@login_required
@admin_required()
@require_POST
def mark_all_notifications_read(request):
    """Mark all notifications as read for the current admin (Admin only)."""
    Notification.objects.filter(recipient=request.user).update(read=True)
    return redirect("core:notification_list")


# ----- In-app tour (mark complete) -----


@login_required
def tour_complete(request):
    """Mark the in-app tour as completed (POST), or redirect away if GET (avoids 405 when terms redirect here)."""
    if request.method != "POST":
        # GET e.g. after terms accept with next=/core/tour/complete/ — redirect to dashboard
        if request.user.is_waiter:
            return redirect(reverse("core:waiter_portal"))
        return redirect(reverse("core:dashboard"))
    current = getattr(request.user, "settings", None) or {}
    request.user.settings = {**current, "tour_completed": True}
    request.user.save(update_fields=["settings"])
    next_url = request.POST.get("next", request.META.get("HTTP_REFERER", "/")) or "/"
    # Never redirect to this same URL (would cause GET 405 or loop)
    if next_url.rstrip("/") == reverse("core:tour_complete").rstrip("/"):
        next_url = "/"
    return redirect(next_url)


# ----- Quick Menu items (Admin only) -----


@login_required
@admin_required()
def menu_item_list(request):
    """List quick menu items (Admin only)."""
    items = MenuItem.objects.all().select_related("category", "variant").order_by("category__order", "order", "name")
    return render(request, "core/menu_item_list.html", {"items": items})


@login_required
@admin_required()
def menu_item_create(request):
    """Create a quick menu item: name, price, discount, photo (Admin only)."""
    from products.models import Category
    categories = Category.objects.all().order_by("order", "name")
    if request.method == "POST":
        name = (request.POST.get("name") or "").strip()
        try:
            price = Decimal((request.POST.get("price") or "0").strip())
        except Exception:
            price = Decimal("0")
        try:
            discount = Decimal((request.POST.get("menu_discount_percent") or "0").strip())
        except Exception:
            discount = Decimal("0")
        cat_id = request.POST.get("category") or None
        category = Category.objects.get(pk=cat_id) if cat_id else None
        order = int((request.POST.get("order") or "0").strip() or "0")
        is_published = request.POST.get("is_published") == "on"
        image = request.FILES.get("image")
        if not name:
            messages.error(request, "Name is required.")
            return redirect("core:menu_item_create")
        try:
            create_menu_item(
                name=name,
                price=price,
                menu_discount_percent=discount,
                image=image,
                category=category,
                order=order,
                is_published=is_published,
            )
            log_action(request.user, "menu_item_created", f"Menu item created: {name}", link="/core/menu-items/")
            messages.success(request, f"Menu item “{name}” added. It will appear on the customer menu when published.")
        except Exception as e:
            messages.error(request, str(e))
        return redirect("core:menu_item_list")
    return render(request, "core/menu_item_form.html", {"title": "Add menu item", "categories": categories})


@login_required
@admin_required()
def menu_item_edit(request, pk):
    """Edit a quick menu item (Admin only)."""
    from products.models import Category
    item = MenuItem.objects.select_related("category", "variant").get(pk=pk)
    categories = Category.objects.all().order_by("order", "name")
    if request.method == "POST":
        name = (request.POST.get("name") or "").strip()
        try:
            price = Decimal((request.POST.get("price") or "0").strip())
        except Exception:
            price = item.price
        try:
            discount = Decimal((request.POST.get("menu_discount_percent") or "0").strip())
        except Exception:
            discount = item.menu_discount_percent
        cat_id = request.POST.get("category") or None
        category = Category.objects.get(pk=cat_id) if cat_id else None
        order = int((request.POST.get("order") or "0").strip() or "0")
        is_published = request.POST.get("is_published") == "on"
        image = request.FILES.get("image")
        if not name:
            messages.error(request, "Name is required.")
            return redirect("core:menu_item_edit", pk=pk)
        try:
            update_menu_item(
                item,
                name=name,
                price=price,
                menu_discount_percent=discount,
                image=image if image else None,
                category=category,
                order=order,
                is_published=is_published,
            )
            if image:
                item.image = image
                item.save(update_fields=["image"])
            log_action(request.user, "menu_item_updated", f"Menu item updated: {name}", link="/core/menu-items/")
            messages.success(request, "Menu item updated.")
        except Exception as e:
            messages.error(request, str(e))
        return redirect("core:menu_item_list")
    return render(request, "core/menu_item_form.html", {"title": "Edit menu item", "item": item, "categories": categories})


@login_required
@admin_required()
def menu_item_delete(request, pk):
    """Delete a quick menu item (Admin only). Deletes linked Product (cascades to Variant and MenuItem)."""
    item = MenuItem.objects.select_related("variant").get(pk=pk)
    name = item.name
    if request.method == "POST":
        if item.variant_id:
            item.variant.product.delete()  # cascades to variant; MenuItem.variant CASCADE removes item
        else:
            item.delete()
        log_action(request.user, "menu_item_deleted", f"Menu item deleted: {name}", link="/core/menu-items/")
        messages.success(request, f"Menu item “{name}” deleted.")
        return redirect("core:menu_item_list")
    return render(request, "core/menu_item_confirm_delete.html", {"item": item})


# ----- Waiter portal (Waiter or Admin) -----


@login_required
def waiter_portal(request):
    """Waiter dashboard: my sales, feedback, suggestions. Read-only except submit suggestion."""
    if not request.user.has_perm("accounts.can_view_waiter_portal"):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied
    user = request.user
    # Orders where this user is waiter (for sales stats and feedback)
    orders_base = Order.objects.filter(waiter=user).exclude(status=Order.Status.CANCELLED)
    # Date range filter
    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()
    if date_from:
        orders_base = orders_base.filter(created_at__date__gte=date_from)
    if date_to:
        orders_base = orders_base.filter(created_at__date__lte=date_to)
    # Only paid orders (have sale) count toward sales
    paid_orders = orders_base.filter(sale__isnull=False)
    total_sales = paid_orders.aggregate(Sum("total"))["total__sum"] or 0
    orders_count = paid_orders.count()
    # Daily breakdown
    daily = (
        paid_orders.annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(total=Sum("total"), count=Count("id"))
        .order_by("-day")[:31]
    )
    # Monthly breakdown
    monthly = (
        paid_orders.annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Sum("total"), count=Count("id"))
        .order_by("-month")[:12]
    )
    # Recent feedback
    feedback_orders = orders_base.filter(
        feedback_rating__isnull=False
    ).exclude(feedback_rating=0).order_by("-updated_at")[:20]
    # My suggestions
    my_suggestions = ServiceSuggestion.objects.filter(user=user).order_by("-created_at")[:20]
    return render(
        request,
        "core/waiter_portal.html",
        {
            "total_sales": total_sales,
            "orders_count": orders_count,
            "daily": daily,
            "monthly": monthly,
            "feedback_orders": feedback_orders,
            "my_suggestions": my_suggestions,
            "date_from": date_from,
            "date_to": date_to,
        },
    )


@login_required
@require_POST
def waiter_suggestion_submit(request):
    """Submit a service suggestion (Waiter only, no edit after)."""
    if not request.user.has_perm("accounts.can_view_waiter_portal"):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied
    message = (request.POST.get("message") or "").strip()
    if not message or len(message) > 2000:
        messages.error(request, "Please enter a suggestion (max 2000 characters).")
        return redirect("core:waiter_portal")
    ServiceSuggestion.objects.create(user=request.user, message=message)
    log_action(request.user, "suggestion_submitted", "Submitted a service suggestion", link="/core/waiter/")
    messages.success(request, "Thank you! Your suggestion has been submitted.")
    return redirect("core:waiter_portal")
