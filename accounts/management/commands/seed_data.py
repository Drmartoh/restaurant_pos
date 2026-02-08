"""Load sample data: categories, products, variants, initial stock."""
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import User
from products.models import Category, Product, ProductVariant
from inventory.models import StockTransaction
from inventory.services import record_stock_in


class Command(BaseCommand):
    help = "Load sample categories, products, variants and initial stock."

    def add_arguments(self, parser):
        parser.add_argument("--no-user", action="store_true", help="Skip creating demo user")

    @transaction.atomic
    def handle(self, *args, **options):
        if not options["no_user"] and not User.objects.filter(username="demo").exists():
            User.objects.create_user(
                username="demo",
                password="demo123",
                role=User.Role.ADMIN,
                email="demo@example.com",
            )
            self.stdout.write(self.style.SUCCESS("Created user demo / demo123 (Admin)"))
        elif not options["no_user"]:
            self.stdout.write("User demo already exists.")
        if not options["no_user"]:
            cashier, created = User.objects.get_or_create(
                username="cashier",
                defaults={
                    "email": "cashier@example.com",
                    "role": User.Role.CASHIER,
                },
            )
            if created:
                cashier.set_password("cashier123")
                cashier.save()
                self.stdout.write(self.style.SUCCESS("Created user cashier / cashier123 (Cashier)"))
            else:
                cashier.set_password("cashier123")
                cashier.role = User.Role.CASHIER
                cashier.is_active = True
                cashier.save()
                self.stdout.write(self.style.SUCCESS("Reset cashier password to cashier123 (Cashier)"))

        waiter, created = User.objects.get_or_create(
            username="waiter",
            defaults={
                "email": "waiter@example.com",
                "first_name": "Demo",
                "last_name": "Waiter",
                "role": User.Role.WAITER,
            },
        )
        if created:
            waiter.set_password("waiter123")
            waiter.save()
            self.stdout.write(self.style.SUCCESS("Created user waiter / waiter123 (Waiter)"))
        else:
            waiter.set_password("waiter123")
            waiter.role = User.Role.WAITER
            waiter.is_active = True
            waiter.save()
            self.stdout.write(self.style.SUCCESS("Reset waiter password to waiter123 (Waiter)"))

        cat_drinks, _ = Category.objects.get_or_create(
            slug="drinks", defaults={"name": "Drinks", "order": 1}
        )
        cat_snacks, _ = Category.objects.get_or_create(
            slug="snacks", defaults={"name": "Snacks", "order": 2}
        )
        cat_other, _ = Category.objects.get_or_create(
            slug="other", defaults={"name": "Other", "order": 99}
        )

        data = [
            ("water-500ml", "Water 500ml", cat_drinks, [("SKU-W500", "5901234123457", Decimal("0.50"), Decimal("0.20"))]),
            ("cola-330ml", "Cola 330ml", cat_drinks, [("SKU-C330", "5901234123458", Decimal("1.20"), Decimal("0.40"))]),
            ("juice-1l", "Juice 1L", cat_drinks, [("SKU-J1L", "5901234123459", Decimal("2.50"), Decimal("1.00"))]),
            ("chips-150g", "Chips 150g", cat_snacks, [("SKU-CH150", "5901234123460", Decimal("1.50"), Decimal("0.60"))]),
            ("cookies-200g", "Cookies 200g", cat_snacks, [("SKU-CO200", "5901234123461", Decimal("2.00"), Decimal("0.80"))]),
        ]
        for slug, name, category, variants in data:
            product, _ = Product.objects.get_or_create(
                slug=slug,
                defaults={"name": name, "category": category, "minimum_stock": 5, "is_active": True},
            )
            for sku, barcode, price, cost in variants:
                v, created = ProductVariant.objects.get_or_create(
                    sku=sku,
                    defaults={
                        "product": product,
                        "barcode": barcode,
                        "price": price,
                        "cost": cost,
                        "is_active": True,
                    },
                )
                if created:
                    record_stock_in(v, 50, source=StockTransaction.Source.PURCHASE, notes="Initial stock")
                    self.stdout.write("  %s / %s - stock 50" % (product.name, sku))

        self.stdout.write(self.style.SUCCESS("Sample data loaded."))
