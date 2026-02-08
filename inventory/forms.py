"""Forms for stock movements (Admin only)."""
from django import forms
from products.models import ProductVariant
from .models import StockTransaction

INPUT_CLASS = "mt-1 w-full rounded-xl border border-stone-300 bg-stone-50/50 px-3 py-2 focus:border-emerald-500 focus:ring-2 focus:ring-emerald-500/20"


class StockInForm(forms.Form):
    variant = forms.ModelChoiceField(
        queryset=ProductVariant.objects.filter(is_active=True).select_related("product").order_by("product__name", "sku"),
        widget=forms.Select(attrs={"class": INPUT_CLASS}),
        label="Product variant",
    )
    quantity = forms.IntegerField(min_value=1, widget=forms.NumberInput(attrs={"class": INPUT_CLASS, "min": 1}))
    source = forms.ChoiceField(
        choices=[
            (StockTransaction.Source.PURCHASE, "Purchase"),
            (StockTransaction.Source.RETURN, "Return"),
        ],
        widget=forms.Select(attrs={"class": INPUT_CLASS}),
    )
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={"class": INPUT_CLASS, "rows": 2, "placeholder": "Optional notes"}))


class StockOutForm(forms.Form):
    variant = forms.ModelChoiceField(
        queryset=ProductVariant.objects.filter(is_active=True).select_related("product").order_by("product__name", "sku"),
        widget=forms.Select(attrs={"class": INPUT_CLASS}),
        label="Product variant",
    )
    quantity = forms.IntegerField(min_value=1, widget=forms.NumberInput(attrs={"class": INPUT_CLASS, "min": 1}))
    source = forms.ChoiceField(
        choices=[
            (StockTransaction.Source.DAMAGE, "Damage"),
            (StockTransaction.Source.ADJUSTMENT, "Adjustment (write-off)"),
        ],
        widget=forms.Select(attrs={"class": INPUT_CLASS}),
    )
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={"class": INPUT_CLASS, "rows": 2, "placeholder": "Optional notes"}))


class StockAdjustForm(forms.Form):
    variant = forms.ModelChoiceField(
        queryset=ProductVariant.objects.filter(is_active=True).select_related("product").order_by("product__name", "sku"),
        widget=forms.Select(attrs={"class": INPUT_CLASS}),
        label="Product variant",
    )
    quantity = forms.IntegerField(
        widget=forms.NumberInput(attrs={"class": INPUT_CLASS, "placeholder": "Positive to add, negative to subtract"}),
        help_text="Positive = add stock, negative = remove stock",
    )
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={"class": INPUT_CLASS, "rows": 2, "placeholder": "Reason for adjustment"}))
