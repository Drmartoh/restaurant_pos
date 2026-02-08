# Generated manually
import uuid
from decimal import Decimal
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("products", "0003_productvariant_menu_discount_percent"),
        ("core", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="MenuItem",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=200)),
                ("price", models.DecimalField(decimal_places=2, default=Decimal("0"), max_digits=12)),
                ("menu_discount_percent", models.DecimalField(blank=True, decimal_places=2, default=Decimal("0"), help_text="Optional discount % (e.g. 10 for 10% off)", max_digits=5)),
                ("image", models.ImageField(blank=True, null=True, upload_to="menu_items/%Y/%m/")),
                ("order", models.PositiveIntegerField(default=0)),
                ("is_published", models.BooleanField(default=True, help_text="Show on customer menu when checked")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("category", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="menu_items", to="products.category")),
                ("variant", models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="menu_item", to="products.productvariant")),
            ],
            options={
                "ordering": ["category__order", "order", "name"],
            },
        ),
    ]
