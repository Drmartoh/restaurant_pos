from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils import timezone

from accounts.permissions import admin_required
from .models import Expense

INPUT_CLASS = "mt-1 w-full rounded-xl border border-stone-300 bg-stone-50/50 px-3 py-2 focus:border-emerald-500 focus:ring-2 focus:ring-emerald-500/20"


@login_required
@admin_required()
def expense_list(request):
    expenses = Expense.objects.all().select_related("recorded_by")[:200]
    return render(request, "expenses/expense_list.html", {"expenses": expenses})


@login_required
@admin_required()
def expense_add(request):
    if request.method == "POST":
        date = request.POST.get("date") or timezone.now().date().isoformat()
        category = request.POST.get("category", "").strip()
        amount = request.POST.get("amount", "0").strip()
        description = request.POST.get("description", "").strip()
        try:
            from decimal import Decimal
            amount = Decimal(amount)
            assert amount >= 0
        except Exception:
            messages.error(request, "Invalid amount.")
            return redirect("expenses:list")
        if not category:
            messages.error(request, "Category is required.")
            return redirect("expenses:list")
        Expense.objects.create(
            date=date,
            category=category,
            amount=amount,
            description=description,
            recorded_by=request.user,
        )
        messages.success(request, "Expense recorded.")
        return redirect("expenses:list")
    return render(request, "expenses/expense_form.html", {"today": timezone.now().date()})
