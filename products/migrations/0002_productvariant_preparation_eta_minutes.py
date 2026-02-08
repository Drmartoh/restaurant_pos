# Generated manually for restaurant/bar POS
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("products", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="productvariant",
            name="preparation_eta_minutes",
            field=models.PositiveIntegerField(
                blank=True,
                default=0,
                help_text="Estimated preparation time in minutes (for customer TAT)",
            ),
        ),
    ]
