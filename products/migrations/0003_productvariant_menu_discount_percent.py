# Generated manually
from decimal import Decimal
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("products", "0002_productvariant_preparation_eta_minutes"),
    ]

    operations = [
        migrations.AddField(
            model_name="productvariant",
            name="menu_discount_percent",
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                default=Decimal("0"),
                help_text="Optional discount % for menu (e.g. 10 for 10% off)",
                max_digits=5,
            ),
        ),
    ]
