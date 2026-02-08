from django.contrib import admin
from .models import StockTransaction


@admin.register(StockTransaction)
class StockTransactionAdmin(admin.ModelAdmin):
    list_display = ("variant", "transaction_type", "source", "quantity", "balance_after", "reference_type", "reference_id", "created_at")
    list_filter = ("transaction_type", "source")
    search_fields = ("variant__sku", "variant__barcode", "reference_id")
    readonly_fields = ("balance_after", "created_at")
    date_hierarchy = "created_at"
