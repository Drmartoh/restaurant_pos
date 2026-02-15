# Generated manually

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0003_add_notification"),
    ]

    operations = [
        migrations.AddField(
            model_name="restaurantsettings",
            name="favicon",
            field=models.ImageField(blank=True, help_text="Browser tab icon (e.g. .ico or .png).", null=True, upload_to="restaurant/"),
        ),
        migrations.AddField(
            model_name="restaurantsettings",
            name="terms_of_use",
            field=models.TextField(blank=True, help_text="Terms of use text shown to users before first use. Leave blank for default."),
        ),
    ]
