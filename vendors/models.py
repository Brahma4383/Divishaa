from decimal import Decimal

from django.contrib.auth.models import User
from django.db import models
from django.db.models import (
    Count, DecimalField, ExpressionWrapper, F, Q, Sum,
)
from django.urls import reverse
from django.utils.text import slugify

from store.uploads import (
    validate_image_extension,
    validate_image_size,
    vendor_banner_path,
    vendor_logo_path,
)


class Vendor(models.Model):
    """
    A boutique selling through the marketplace.

    A vendor is created when a seller signs up, but their products stay hidden
    from the storefront until a staff member ticks ``is_approved``.
    """

    PLACEHOLDER_LOGO = (
        "https://images.unsplash.com/photo-1441984904996-e0b6ba687e04"
        "?auto=format&fit=crop&q=80&w=400"
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='vendor')

    shop_name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    tagline = models.CharField(max_length=180, blank=True)
    description = models.TextField(blank=True)

    logo = models.ImageField(
        upload_to=vendor_logo_path, blank=True, null=True,
        validators=[validate_image_extension, validate_image_size],
    )
    banner = models.ImageField(
        upload_to=vendor_banner_path, blank=True, null=True,
        validators=[validate_image_extension, validate_image_size],
    )

    contact_email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField('State / Province', max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True, default='India')

    is_approved = models.BooleanField(
        default=False,
        help_text="Until this is ticked, none of this shop's products appear on the storefront.",
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Untick to temporarily pull a shop and all of its products offline.',
    )

    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['shop_name']

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.shop_name) or 'shop'
            slug = base_slug
            counter = 2
            while Vendor.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.shop_name

    def get_absolute_url(self):
        return reverse('boutique', args=[self.slug])

    # ------------------------------------------------------------------ state
    @property
    def is_live(self):
        """Whether this shop's products are visible to shoppers."""
        return self.is_approved and self.is_active

    @property
    def status_label(self):
        if not self.is_active:
            return 'Suspended'
        return 'Approved' if self.is_approved else 'Awaiting approval'

    # ------------------------------------------------------------------ media
    @property
    def display_logo(self):
        return self.logo.url if self.logo else self.PLACEHOLDER_LOGO

    @property
    def initials(self):
        return ''.join(word[0].upper() for word in self.shop_name.split()[:2]) or 'S'

    # ------------------------------------------------------------- statistics
    @property
    def product_count(self):
        return self.dresses.count()

    @property
    def live_product_count(self):
        return self.dresses.filter(is_available=True).count()

    @property
    def out_of_stock_count(self):
        return (
            self.dresses
            .annotate(stock=Sum('variants__stock_quantity'))
            .filter(Q(stock=0) | Q(stock__isnull=True))
            .count()
        )

    def sales_totals(self):
        """Units sold, distinct orders and gross revenue, in a single query."""
        line_total = ExpressionWrapper(
            F('price') * F('quantity'),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        )
        totals = self.order_items.aggregate(
            units=Sum('quantity'),
            orders=Count('order', distinct=True),
            revenue=Sum(line_total),
        )
        return {
            'units': totals['units'] or 0,
            'orders': totals['orders'] or 0,
            'revenue': totals['revenue'] or Decimal('0.00'),
        }
