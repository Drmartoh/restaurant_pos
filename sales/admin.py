from django.contrib import admin
from .models import Sale, SaleItem


class SaleItemInline(admin.TabularInline):
    model = SaleItem
    raw_id_fields = ("variant",)
    readonly_fields = ("line_total",)
    extra = 0


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ("receipt_number", "status", "total", "payment_method", "cashier", "created_at")
    list_filter = ("status", "payment_method")
    search_fields = ("receipt_number", "payment_reference")
    readonly_fields = ("receipt_number", "subtotal", "tax_amount", "total", "created_at", "completed_at")
    inlines = [SaleItemInline]
    date_hierarchy = "created_at"


@admin.register(SaleItem)
class SaleItemAdmin(admin.ModelAdmin):
    list_display = ("sale", "variant", "quantity", "unit_price", "line_total")
    list_filter = ("sale__status",)
    raw_id_fields = ("sale", "variant")
