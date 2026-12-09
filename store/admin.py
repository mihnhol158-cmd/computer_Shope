from django.contrib import admin
from .models import Category, Product, ProductImage, Order, OrderItem


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "icon"]
    prepopulated_fields = {"slug": ("name",)}


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "brand", "category", "price", "stock", "is_active"]
    list_editable = ["price", "stock", "is_active"]
    inlines = [ProductImageInline]
    list_filter = ["category", "brand", "usage", "is_active"]
    search_fields = ["name", "brand", "cpu"]
    prepopulated_fields = {"slug": ("name",)}
    fieldsets = [
        (None, {"fields": ["category", "name", "slug", "brand", "usage", "description", "image", "is_active"]}),
        ("Specifications", {"fields": ["model_number", "cpu", "ram", "storage", "gpu", "display", "warranty_months"]}),
        ("Price & stock", {"fields": ["price", "old_price", "stock", "gifts"]}),
    ]


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = ["product", "price", "quantity"]

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["id", "full_name", "payment_method", "status", "created_at"]
    list_filter = ["status", "payment_method"]
    search_fields = ["full_name", "email", "phone"]
    readonly_fields = ["created_at"]
    inlines = [OrderItemInline]
