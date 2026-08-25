from django.contrib import admin
from django.utils.html import format_html

from .models import (
    Category,
    Dress,
    DressVariant,
    NewsletterSubscriber,
    Review,
)


class DressVariantInline(admin.TabularInline):
    model = DressVariant
    extra = 1
    fields = ('color_name', 'color_hex', 'size', 'stock_quantity', 'variant_image', 'image_url')


class ReviewInline(admin.TabularInline):
    model = Review
    extra = 0
    readonly_fields = ('user', 'rating', 'title', 'comment', 'created_at')
    can_delete = True


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('thumbnail', 'name', 'slug', 'product_count', 'display_order', 'is_active')
    list_display_links = ('thumbnail', 'name')
    list_editable = ('display_order', 'is_active')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'description')

    @admin.display(description='')
    def thumbnail(self, obj):
        return format_html(
            '<img src="{}" style="height:42px;width:42px;object-fit:cover;border-radius:6px;">',
            obj.display_image,
        )


@admin.register(Dress)
class DressAdmin(admin.ModelAdmin):
    list_display = (
        'thumbnail', 'title', 'category', 'base_price', 'sale_price',
        'total_stock', 'is_available', 'is_featured', 'is_new_arrival',
    )
    list_display_links = ('thumbnail', 'title')
    list_editable = ('is_available', 'is_featured', 'is_new_arrival')
    list_filter = ('category', 'is_available', 'is_featured', 'is_new_arrival', 'created_at')
    search_fields = ('title', 'description', 'fabric')
    prepopulated_fields = {'slug': ('title',)}
    date_hierarchy = 'created_at'
    inlines = [DressVariantInline, ReviewInline]
    fieldsets = (
        ('Basics', {
            'fields': ('category', 'title', 'slug', 'short_description', 'description'),
        }),
        ('Pricing', {
            'fields': ('base_price', 'sale_price'),
        }),
        ('Imagery', {
            'fields': ('primary_image', 'image_url'),
        }),
        ('Product details', {
            'fields': ('fabric', 'care_instructions'),
        }),
        ('Visibility', {
            'fields': ('is_available', 'is_featured', 'is_new_arrival'),
        }),
    )
    actions = ['mark_featured', 'mark_available', 'mark_unavailable']

    @admin.display(description='')
    def thumbnail(self, obj):
        return format_html(
            '<img src="{}" style="height:56px;width:44px;object-fit:cover;border-radius:6px;">',
            obj.display_image,
        )

    @admin.action(description='Mark selected dresses as featured')
    def mark_featured(self, request, queryset):
        updated = queryset.update(is_featured=True)
        self.message_user(request, f"{updated} dress(es) marked as featured.")

    @admin.action(description='Mark selected dresses as available')
    def mark_available(self, request, queryset):
        updated = queryset.update(is_available=True)
        self.message_user(request, f"{updated} dress(es) are now available.")

    @admin.action(description='Mark selected dresses as unavailable')
    def mark_unavailable(self, request, queryset):
        updated = queryset.update(is_available=False)
        self.message_user(request, f"{updated} dress(es) hidden from the storefront.")


@admin.register(DressVariant)
class DressVariantAdmin(admin.ModelAdmin):
    list_display = ('dress', 'color_name', 'size', 'stock_quantity')
    list_filter = ('size', 'color_name')
    list_editable = ('stock_quantity',)
    search_fields = ('dress__title', 'color_name')


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('dress', 'user', 'rating', 'title', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('dress__title', 'user__username', 'comment')


@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(admin.ModelAdmin):
    list_display = ('email', 'created_at')
    search_fields = ('email',)
