"""Create/update MenuItem and linked Product/ProductVariant."""
from decimal import Decimal
from django.db import transaction
from django.utils.text import slugify
from products.models import Category, Product, ProductVariant
from .models import MenuItem


def _unique_slug(base, model_class, pk=None):
    """Generate unique slug for Product."""
    slug = slugify(base) or "item"
    if pk:
        qs = model_class.objects.exclude(pk=pk)
    else:
        qs = model_class.objects.all()
    if not qs.filter(slug=slug).exists():
        return slug
    import uuid
    short = str(uuid.uuid4())[:8]
    return f"{slug}-{short}"


def _unique_sku():
    """Generate unique SKU for variant."""
    from django.db.models import Max
    prefix = "MENU-"
    last = ProductVariant.objects.filter(sku__startswith=prefix).aggregate(Max("sku"))["sku__max"]
    if last:
        try:
            num = int(last.split("-")[-1]) + 1
        except ValueError:
            num = 1
    else:
        num = 1
    return f"{prefix}{num}"


@transaction.atomic
def create_menu_item(name, price, menu_discount_percent=0, image=None, category=None, order=0, is_published=True):
    """Create MenuItem and linked Product + ProductVariant. Returns the MenuItem."""
    slug = _unique_slug(name, Product)
    sku = _unique_sku()
    product = Product.objects.create(
        name=name,
        slug=slug,
        category=category,
        description="",
        is_active=True,
    )
    variant = ProductVariant.objects.create(
        product=product,
        name="",
        sku=sku,
        price=price,
        menu_discount_percent=menu_discount_percent or Decimal("0"),
        is_active=True,
        order=0,
    )
    menu_item = MenuItem.objects.create(
        name=name,
        price=price,
        menu_discount_percent=menu_discount_percent or Decimal("0"),
        image=image,
        category=category,
        order=order,
        is_published=is_published,
        variant=variant,
    )
    return menu_item


@transaction.atomic
def update_menu_item(menu_item, name=None, price=None, menu_discount_percent=None, image=None, category=None, order=None, is_published=None):
    """Update MenuItem and linked Product/Variant."""
    if name is not None:
        menu_item.name = name
        if menu_item.variant_id:
            menu_item.variant.product.name = name
            menu_item.variant.product.save(update_fields=["name"])
    if price is not None:
        menu_item.price = price
        if menu_item.variant_id:
            menu_item.variant.price = price
            menu_item.variant.save(update_fields=["price"])
    if menu_discount_percent is not None:
        menu_item.menu_discount_percent = menu_discount_percent
        if menu_item.variant_id:
            menu_item.variant.menu_discount_percent = menu_discount_percent
            menu_item.variant.save(update_fields=["menu_discount_percent"])
    if image is not None:
        menu_item.image = image
    if category is not None:
        menu_item.category = category
        if menu_item.variant_id:
            menu_item.variant.product.category = category
            menu_item.variant.product.save(update_fields=["category"])
    if order is not None:
        menu_item.order = order
    if is_published is not None:
        menu_item.is_published = is_published
    menu_item.save()
    return menu_item
