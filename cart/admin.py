from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('dress', 'title', 'price', 'quantity', 'size', 'color', 'total_price')
    can_delete = False

    @admin.display(description='Line total')
    def total_price(self, obj):
        return f"{obj.total_price:.2f}"


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('number', 'full_name', 'email', 'total', 'payment_method', 'status', 'created_at')
    list_filter = ('status', 'payment_method', 'created_at')
    list_editable = ('status',)
    search_fields = ('number', 'first_name', 'last_name', 'email', 'phone')
    date_hierarchy = 'created_at'
    readonly_fields = ('number', 'subtotal', 'shipping_cost', 'tax', 'total', 'created_at', 'updated_at')
    inlines = [OrderItemInline]
    fieldsets = (
        ('Order', {'fields': ('number', 'user', 'status', 'payment_method', 'created_at', 'updated_at')}),
        ('Customer', {'fields': ('first_name', 'last_name', 'email', 'phone')}),
        ('Shipping', {'fields': (
            'address_line1', 'address_line2', 'city', 'state', 'postal_code', 'country', 'order_notes',
        )}),
        ('Totals', {'fields': ('subtotal', 'shipping_cost', 'tax', 'total')}),
    )
    actions = ['mark_shipped', 'mark_delivered']

    @admin.action(description='Mark selected orders as shipped')
    def mark_shipped(self, request, queryset):
        updated = queryset.update(status='shipped')
        self.message_user(request, f"{updated} order(s) marked as shipped.")

    @admin.action(description='Mark selected orders as delivered')
    def mark_delivered(self, request, queryset):
        updated = queryset.update(status='delivered')
        self.message_user(request, f"{updated} order(s) marked as delivered.")
