from django.contrib import admin
from .models import Expense


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("date", "category", "amount", "description", "recorded_by", "created_at")
    list_filter = ("category", "date")
    search_fields = ("category", "description")
