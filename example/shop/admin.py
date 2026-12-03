"""Plain ModelAdmins: nothing here knows about django-super-ui, and that is the point."""
from django.contrib import admin

from .models import Category, Customer, Order, OrderLine, Product, Ticket


class OrderLineInline(admin.TabularInline):
    model = OrderLine
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("__str__", "customer", "status", "total", "created_at")
    list_filter = ("status", "created_at", "customer__country")
    search_fields = ("id", "customer__name", "customer__email")
    date_hierarchy = "created_at"
    inlines = [OrderLineInline]
    list_select_related = ("customer",)


@admin.register(OrderLine)
class OrderLineAdmin(admin.ModelAdmin):
    list_display = ("order", "product", "quantity", "price")
    list_select_related = ("order", "product")


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "country", "joined_at")
    list_filter = ("country",)
    search_fields = ("name", "email")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "stock", "active")
    list_filter = ("category", "active")
    list_editable = ("price", "stock", "active")
    search_fields = ("name",)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("subject", "customer", "priority", "open", "created_at")
    list_filter = ("open", "priority")
    search_fields = ("subject", "customer__name")
