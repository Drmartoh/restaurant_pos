# Generated manually to add waiter portal permission

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_add_can_manage_users"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="user",
            options={
                "permissions": [
                    ("can_sell", "Can process sales (POS)"),
                    ("can_manage_stock", "Can manage stock / inventory"),
                    ("can_view_reports", "Can view reports"),
                    ("can_manage_users", "Can manage users"),
                    ("can_view_waiter_portal", "Can view waiter portal"),
                ]
            },
        ),
    ]
