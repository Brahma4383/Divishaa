from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg, Count, Sum
from django.urls import reverse
from django.utils.text import slugify

from .uploads import (
    avatar_path,
    category_image_path,
    dress_image_path,
    validate_image_extension,
    validate_image_size,
    variant_image_path,
)


class LiveDressManager(models.Manager):
    """
    Storefront manager: only products a shopper is allowed to see.

    A dress is live when the vendor has published it *and* the shop behind it
    has been approved and is still active. Use ``Dress.objects`` in the vendor
    dashboard and admin, ``Dress.live`` everywhere a customer can reach.
    """

    def get_queryset(self):
        return (
            super().get_queryset()
            .filter(
                is_available=True,
                vendor__is_approved=True,
                vendor__is_active=True,
            )
        )


class Category(models.Model):
    """
    Categories for dresses (e.g., Evening Wear, Summer Dresses, Casual).
    """
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True, null=True)
    image = models.ImageField(
        upload_to=category_image_path, blank=True, null=True,
        validators=[validate_image_extension, validate_image_size],
    )
    image_url = models.URLField(
        max_length=500, blank=True,
        help_text="Optional remote image, used when no file is uploaded.",
    )
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['display_order', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('category_detail', args=[self.slug])

    @property
    def display_image(self):
        if self.image:
            return self.image.url
        return self.image_url or Dress.PLACEHOLDER_IMAGE

    @property
    def product_count(self):
        return Dress.live.filter(category=self).count()


class Dress(models.Model):
    """
    Main product model representing a fashion dress.
    """
    PLACEHOLDER_IMAGE = (
        "https://images.unsplash.com/photo-1539571696357-5a69c17a67c6"
        "?auto=format&fit=crop&q=80&w=800"
    )

    vendor = models.ForeignKey(
        'vendors.Vendor', on_delete=models.CASCADE, related_name='dresses',
        null=True, blank=True,
        help_text='The shop that owns and fulfils this product.',
    )
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='dresses')
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=250, unique=True, blank=True)
    description = models.TextField()
    short_description = models.CharField(max_length=250, blank=True)

    base_price = models.DecimalField(max_digits=8, decimal_places=2)
    sale_price = models.DecimalField(
        max_digits=8, decimal_places=2, blank=True, null=True,
        help_text="Set a lower price to put this dress on sale.",
    )

    primary_image = models.ImageField(
        upload_to=dress_image_path, blank=True, null=True,
        validators=[validate_image_extension, validate_image_size],
        help_text='Uploaded to media/dresses/<your-shop>/.',
    )
    image_url = models.URLField(
        max_length=500, blank=True,
        help_text="Optional remote image, used when no file is uploaded.",
    )

    fabric = models.CharField(max_length=120, blank=True)
    care_instructions = models.TextField(blank=True)

    is_available = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    is_new_arrival = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = models.Manager()
    live = LiveDressManager()

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['slug']),
            models.Index(fields=['-created_at']),
            models.Index(fields=['vendor', '-created_at']),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title) or 'dress'
            slug = base_slug
            counter = 2
            while Dress.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('dress_detail', args=[self.slug])

    # ------------------------------------------------------------------ pricing
    @property
    def on_sale(self):
        return self.sale_price is not None and self.sale_price < self.base_price

    @property
    def current_price(self):
        return self.sale_price if self.on_sale else self.base_price

    @property
    def discount_percent(self):
        if not self.on_sale or not self.base_price:
            return 0
        saved = (self.base_price - self.sale_price) / self.base_price * 100
        return int(saved.quantize(Decimal('1')))

    @property
    def savings(self):
        """Absolute amount knocked off the full price."""
        if not self.on_sale:
            return Decimal('0.00')
        return (self.base_price - self.sale_price).quantize(Decimal('0.01'))

    # ------------------------------------------------------------------ imagery
    @property
    def display_image(self):
        if self.primary_image:
            return self.primary_image.url
        return self.image_url or self.PLACEHOLDER_IMAGE

    @property
    def gallery(self):
        """Primary image followed by any distinct variant imagery."""
        images = [self.display_image]
        for variant in self.variants.all():
            url = variant.display_image
            if url and url not in images:
                images.append(url)
        return images

    # ------------------------------------------------------------------ stock
    @property
    def total_stock(self):
        return self.variants.aggregate(total=Sum('stock_quantity'))['total'] or 0

    @property
    def in_stock(self):
        return self.is_available and (self.total_stock > 0 or not self.variants.exists())

    @property
    def sizes(self):
        seen, result = set(), []
        for variant in self.variants.all():
            if variant.size not in seen:
                seen.add(variant.size)
                result.append(variant)
        order = {code: index for index, (code, _) in enumerate(DressVariant.SIZE_CHOICES)}
        return sorted(result, key=lambda v: order.get(v.size, 99))

    @property
    def colors(self):
        seen, result = set(), []
        for variant in self.variants.all():
            if variant.color_name not in seen:
                seen.add(variant.color_name)
                result.append(variant)
        return result

    # ------------------------------------------------------------------ reviews
    @property
    def average_rating(self):
        value = self.reviews.aggregate(avg=Avg('rating'))['avg']
        return round(value, 1) if value else 0

    @property
    def review_count(self):
        return self.reviews.aggregate(total=Count('id'))['total']

    @property
    def rating_stars(self):
        """A list of 5 booleans so templates can render stars without maths."""
        rating = self.average_rating or 0
        return [index <= rating for index in range(1, 6)]


class DressVariant(models.Model):
    """
    Handles specific variations like Size and Color for each dress.
    """
    SIZE_CHOICES = [
        ('XS', 'Extra Small'),
        ('S', 'Small'),
        ('M', 'Medium'),
        ('L', 'Large'),
        ('XL', 'Extra Large'),
    ]

    dress = models.ForeignKey(Dress, on_delete=models.CASCADE, related_name='variants')
    color_name = models.CharField(max_length=50, help_text="e.g., Crimson Red, Navy Blue")
    color_hex = models.CharField(max_length=7, default="#000000", help_text="Hex code e.g., #FF0000")
    size = models.CharField(max_length=5, choices=SIZE_CHOICES)
    stock_quantity = models.PositiveIntegerField(default=0)
    variant_image = models.ImageField(
        upload_to=variant_image_path, blank=True, null=True,
        validators=[validate_image_extension, validate_image_size],
    )
    image_url = models.URLField(max_length=500, blank=True)

    class Meta:
        ordering = ['color_name', 'size']
        unique_together = [('dress', 'color_name', 'size')]

    def __str__(self):
        return f"{self.dress.title} - {self.color_name} ({self.size})"

    @property
    def display_image(self):
        if self.variant_image:
            return self.variant_image.url
        return self.image_url

    @property
    def in_stock(self):
        return self.stock_quantity > 0


class Review(models.Model):
    """A customer review attached to a dress."""
    dress = models.ForeignKey(Dress, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveSmallIntegerField(
        default=5, validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    title = models.CharField(max_length=150, blank=True)
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = [('dress', 'user')]

    def __str__(self):
        return f"{self.dress.title} - {self.rating}/5 by {self.user.username}"

    @property
    def stars(self):
        return [index <= self.rating for index in range(1, 6)]


class NewsletterSubscriber(models.Model):
    email = models.EmailField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.email


# Contact enquiries are deliberately not modelled: they are emailed straight to
# the shop owner (see store/emails.py) and never touch the database.
