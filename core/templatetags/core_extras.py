"""Template tags: currency (KES) formatting and discount price."""
from decimal import Decimal
from django import template

register = template.Library()

CURRENCY_SYMBOL = "KSh"


@register.filter
def currency_kes(value):
    """Format number as Kenya Shillings e.g. KSh 1,500.00"""
    if value is None:
        return f"{CURRENCY_SYMBOL} 0.00"
    try:
        return f"{CURRENCY_SYMBOL} {float(value):,.2f}"
    except (TypeError, ValueError):
        return str(value)


@register.filter
def discount_price(price, percent):
    """Return price after discount. percent e.g. 10 for 10% off."""
    if price is None or percent is None:
        return price
    try:
        p = Decimal(str(price))
        pc = Decimal(str(percent))
        if pc <= 0:
            return p
        return (p * (100 - pc) / 100).quantize(Decimal("0.01"))
    except Exception:
        return price
