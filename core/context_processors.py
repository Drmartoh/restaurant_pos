"""Context processors: restaurant settings, currency (KES), and admin notifications."""
from .models import get_restaurant, Notification

CURRENCY_CODE = "KES"
CURRENCY_SYMBOL = "KSh"


def restaurant(request):
    """Add restaurant settings to template context."""
    return {"restaurant": get_restaurant()}


def currency(request):
    """Add currency (Kenya Shillings) to template context."""
    return {"CURRENCY_CODE": CURRENCY_CODE, "CURRENCY_SYMBOL": CURRENCY_SYMBOL}


def admin_notifications(request):
    """Add unread notification count for admin users (for bell icon)."""
    if request.user.is_authenticated and getattr(request.user, "is_admin", False):
        count = Notification.objects.filter(recipient=request.user, read=False).count()
        return {"admin_unread_notifications": count}
    return {"admin_unread_notifications": 0}
