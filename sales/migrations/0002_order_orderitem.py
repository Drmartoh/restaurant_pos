# Generated manually for restaurant/bar POS
import uuid
from decimal import Decimal
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("products", "0002_productvariant_preparation_eta_minutes"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("sales", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Order",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("order_number", models.CharField(db_index=True, max_length=50, unique=True)),
                ("customer_name", models.CharField(blank=True, max_length=200)),
                ("table_number", models.CharField(blank=True, max_length=50)),
                ("status", models.CharField(
                    choices=[
                        ("pending", "Pending"),
                        ("preparing", "Preparing"),
                        ("ready", "Ready"),
                        ("served", "Served"),
                        ("cancelled", "Cancelled"),
                    ],
                    default="pending",
                    max_length=20,
                )),
                ("source", models.CharField(
                    choices=[("counter", "Counter"), ("menu_link", "Menu (QR / link)")],
                    default="menu_link",
                    max_length=20,
                )),
                ("total", models.DecimalField(decimal_places=2, default=Decimal("0"), max_digits=12)),
                ("tat_expected_minutes", models.PositiveIntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("served_at", models.DateTimeField(blank=True, null=True)),
                ("feedback_rating", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("feedback_comment", models.TextField(blank=True)),
                ("notes", models.TextField(blank=True)),
                ("sale", models.OneToOneField(
                    blank=True,
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name="order",
                    to="sales.sale",
                )),
                ("waiter", models.ForeignKey(
                    blank=True,
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name="orders_served",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="OrderItem",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("quantity", models.PositiveIntegerField(default=1)),
                ("unit_price", models.DecimalField(decimal_places=2, max_digits=12)),
                ("line_total", models.DecimalField(decimal_places=2, default=Decimal("0"), max_digits=12)),
                ("eta_minutes", models.PositiveIntegerField(default=0)),
                ("order", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="items", to="sales.order")),
                ("variant", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="order_items", to="products.productvariant")),
            ],
            options={
                "ordering": ["id"],
            },
        ),
    ]
