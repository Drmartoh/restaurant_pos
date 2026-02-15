from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from accounts.permissions import admin_required

from .forms import CategoryForm, ProductForm, ProductVariantForm
from .models import Category, Product, ProductVariant


@login_required
def product_list(request):
    """List products. Admin sees all (including inactive); others see active only. Optional search by name or SKU."""
    from django.db.models import Q
    qs = Product.objects.select_related("category").prefetch_related("variants").order_by("name")
    if not request.user.is_admin:
        qs = qs.filter(is_active=True)
    search = request.GET.get("q", "").strip()
    if search:
        qs = qs.filter(
            Q(name__icontains=search) | Q(variants__sku__icontains=search) | Q(variants__barcode__icontains=search)
        ).distinct()
    return render(request, "products/product_list.html", {"products": qs, "search_query": search})


@login_required
def product_detail(request, pk):
    """Product detail with variants (all logged-in users)."""
    product = get_object_or_404(Product, pk=pk)
    return render(request, "products/product_detail.html", {"product": product})


# ---------- Categories (Admin only) ----------
@login_required
@admin_required()
def category_list(request):
    """List categories with CRUD actions."""
    categories = Category.objects.all().order_by("order", "name")
    return render(request, "products/category_list.html", {"categories": categories})


@login_required
@admin_required()
def category_create(request):
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Category created.")
            return redirect("products:category_list")
    else:
        form = CategoryForm()
    return render(request, "products/category_form.html", {"form": form, "title": "Add category"})


@login_required
@admin_required()
def category_edit(request, pk):
    cat = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        form = CategoryForm(request.POST, instance=cat)
        if form.is_valid():
            form.save()
            messages.success(request, "Category updated.")
            return redirect("products:category_list")
    else:
        form = CategoryForm(instance=cat)
    return render(request, "products/category_form.html", {"form": form, "title": "Edit category", "category": cat})


@login_required
@admin_required()
def category_delete(request, pk):
    cat = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        name = cat.name
        cat.delete()
        messages.success(request, f"Category “{name}” deleted.")
        return redirect("products:category_list")
    return render(request, "products/category_confirm_delete.html", {"category": cat})


# ---------- Products (Admin only) ----------
@login_required
@admin_required()
def product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST)
        if form.is_valid():
            product = form.save()
            messages.success(request, "Product created. Add variants below.")
            return redirect("products:detail", pk=product.pk)
    else:
        form = ProductForm()
    return render(request, "products/product_form.html", {"form": form, "title": "Add product"})


@login_required
@admin_required()
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, "Product updated.")
            return redirect("products:detail", pk=product.pk)
    else:
        form = ProductForm(instance=product)
    return render(request, "products/product_form.html", {"form": form, "title": "Edit product", "product": product})


@login_required
@admin_required()
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        name = product.name
        product.delete()
        messages.success(request, f"Product “{name}” deleted.")
        return redirect("products:list")
    return render(request, "products/product_confirm_delete.html", {"product": product})


# ---------- Variants (Admin only) ----------
@login_required
@admin_required()
def variant_create(request, product_pk):
    product = get_object_or_404(Product, pk=product_pk)
    if request.method == "POST":
        form = ProductVariantForm(request.POST)
        if form.is_valid():
            variant = form.save(commit=False)
            variant.product = product
            variant.save()
            messages.success(request, "Variant added.")
            return redirect("products:detail", pk=product.pk)
    else:
        form = ProductVariantForm()
    return render(request, "products/variant_form.html", {"form": form, "title": "Add variant", "product": product})


@login_required
@admin_required()
def variant_edit(request, pk):
    variant = get_object_or_404(ProductVariant, pk=pk)
    if request.method == "POST":
        form = ProductVariantForm(request.POST, instance=variant)
        if form.is_valid():
            form.save()
            messages.success(request, "Variant updated.")
            return redirect("products:detail", pk=variant.product_id)
    else:
        form = ProductVariantForm(instance=variant)
    return render(request, "products/variant_form.html", {"form": form, "title": "Edit variant", "product": variant.product})


@login_required
@admin_required()
def variant_delete(request, pk):
    variant = get_object_or_404(ProductVariant, pk=pk)
    product_pk = variant.product_id
    if request.method == "POST":
        sku = variant.sku
        variant.delete()
        messages.success(request, f"Variant “{sku}” deleted.")
        return redirect("products:detail", pk=product_pk)
    return render(request, "products/variant_confirm_delete.html", {"variant": variant})
