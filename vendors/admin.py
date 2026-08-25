from django.contrib import admin
from django.utils.html import format_html

from .models import Vendor


@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display = (
        'thumbnail', 'shop_name', 'user', 'city',
        'product_count', 'is_approved', 'is_active', 'joined_at',
    )
    list_display_links = ('thumbnail', 'shop_name')
    list_editable = ('is_approved', 'is_active')
    list_filter = ('is_approved', 'is_active', 'country', 'joined_at')
    search_fields = ('shop_name', 'user__username', 'user__email', 'contact_email', 'city')
    prepopulated_fields = {'slug': ('shop_name',)}
    readonly_fields = ('joined_at',)
    date_hierarchy = 'joined_at'
    actions = ['approve_shops', 'suspend_shops', 'reinstate_shops']
    fieldsets = (
        ('Shop', {'fields': ('user', 'shop_name', 'slug', 'tagline', 'description')}),
        ('Imagery', {'fields': ('logo', 'banner')}),
        ('Contact', {'fields': ('contact_email', 'phone', 'city', 'state', 'country')}),
        ('Status', {
            'fields': ('is_approved', 'is_active', 'joined_at'),
            'description': 'Products only reach the storefront while the shop is approved and active.',
        }),
    )

    @admin.display(description='')
    def thumbnail(self, obj):
        return format_html(
            '<img src="{}" style="height:40px;width:40px;object-fit:cover;border-radius:50%;">',
            obj.display_logo,
        )

    @admin.action(description='Approve selected shops (products go live)')
    def approve_shops(self, request, queryset):
        updated = queryset.update(is_approved=True)
        self.message_user(request, f"{updated} shop(s) approved.")

    @admin.action(description='Suspend selected shops (products come offline)')
    def suspend_shops(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} shop(s) suspended.")

    @admin.action(description='Reinstate selected shops')
    def reinstate_shops(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f"{updated} shop(s) reinstated.")
