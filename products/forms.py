"""Forms for product CRUD (Admin only)."""
from decimal import Decimal
from django import forms
from django.utils.text import slugify
from .models import Category, Product, ProductVariant

INPUT_CLASS = "mt-1 w-full rounded-xl border border-stone-300 bg-stone-50/50 px-3 py-2 focus:border-emerald-500 focus:ring-2 focus:ring-emerald-500/20"


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name", "description", "order")
        widgets = {
            "name": forms.TextInput(attrs={"class": INPUT_CLASS, "placeholder": "e.g. Drinks"}),
            "description": forms.Textarea(attrs={"class": INPUT_CLASS, "rows": 2}),
            "order": forms.NumberInput(attrs={"class": INPUT_CLASS, "min": 0}),
        }

    def save(self, commit=True):
        instance = super().save(commit=False)
        if not instance.slug:
            base = slugify(instance.name) or "category"
            instance.slug = base
            n = 1
            while Category.objects.filter(slug=instance.slug).exclude(pk=instance.pk).exists():
                instance.slug = f"{base}-{n}"
                n += 1
        if commit:
            instance.save()
        return instance


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ("name", "category", "description", "minimum_stock", "is_active")
        widgets = {
            "name": forms.TextInput(attrs={"class": INPUT_CLASS, "placeholder": "Product name"}),
            "category": forms.Select(attrs={"class": INPUT_CLASS}),
            "description": forms.Textarea(attrs={"class": INPUT_CLASS, "rows": 3}),
            "minimum_stock": forms.NumberInput(attrs={"class": INPUT_CLASS, "min": 0}),
            "is_active": forms.CheckboxInput(attrs={"class": "rounded border-stone-300"}),
        }

    def save(self, commit=True):
        instance = super().save(commit=False)
        if not instance.slug:
            base = slugify(instance.name) or "product"
            instance.slug = base
            n = 1
            while Product.objects.filter(slug=instance.slug).exclude(pk=instance.pk).exists():
                instance.slug = f"{base}-{n}"
                n += 1
        if commit:
            instance.save()
        return instance


class ProductVariantForm(forms.ModelForm):
    class Meta:
        model = ProductVariant
        fields = ("name", "sku", "barcode", "price", "cost", "expiry_date", "is_active", "order", "preparation_eta_minutes", "menu_discount_percent")
        widgets = {
            "name": forms.TextInput(attrs={"class": INPUT_CLASS, "placeholder": "e.g. 500ml (optional)"}),
            "sku": forms.TextInput(attrs={"class": INPUT_CLASS, "placeholder": "Unique SKU"}),
            "barcode": forms.TextInput(attrs={"class": INPUT_CLASS, "placeholder": "Barcode (optional)"}),
            "price": forms.NumberInput(attrs={"class": INPUT_CLASS, "min": 0, "step": "0.01"}),
            "cost": forms.NumberInput(attrs={"class": INPUT_CLASS, "min": 0, "step": "0.01"}),
            "expiry_date": forms.DateInput(attrs={"class": INPUT_CLASS, "type": "date"}),
            "is_active": forms.CheckboxInput(attrs={"class": "rounded border-stone-300"}),
            "order": forms.NumberInput(attrs={"class": INPUT_CLASS, "min": 0}),
            "preparation_eta_minutes": forms.NumberInput(attrs={"class": INPUT_CLASS, "min": 0, "placeholder": "e.g. 2 (cocktail), 15 (burger)"}),
            "menu_discount_percent": forms.NumberInput(attrs={"class": INPUT_CLASS, "min": 0, "max": 100, "step": "0.01", "placeholder": "e.g. 10 for 10% off"}),
        }
