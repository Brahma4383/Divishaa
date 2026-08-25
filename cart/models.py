import uuid
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import User
from django.db import models
from django.urls import reverse

from store.models import Dress


def generate_order_number():
    prefix = getattr(settings, 'ORDER_PREFIX', 'DVC')
    return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]

    PAYMENT_CHOICES = [
        ('cod', 'Cash on delivery'),
        ('card', 'Card on delivery'),
        ('upi', 'UPI / bank transfer'),
    ]

    number = models.CharField(max_length=20, unique=True, default=generate_order_number, editable=False)
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='orders',
    )

    # Contact
    first_name = models.CharField(max_length=60)
    last_name = models.CharField(max_length=60)
    email = models.EmailField()
    phone = models.CharField(max_length=30)

    # Shipping address
    address_line1 = models.CharField('Address', max_length=200)
    address_line2 = models.CharField('Apartment, suite (optional)', max_length=200, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField('State / Province', max_length=100)
    postal_code = models.CharField('Postal code', max_length=20)
    country = models.CharField(max_length=100, default='India')
    order_notes = models.TextField(blank=True)

    # Money
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    shipping_cost = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    total = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))

    payment_method = models.CharField(max_length=10, choices=PAYMENT_CHOICES, default='cod')
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default='pending')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['number'])]

    def __str__(self):
        return self.number

    def get_absolute_url(self):
        return reverse('order_complete', args=[self.number])

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def item_count(self):
        return sum(item.quantity for item in self.items.all())

    @property
    def shipping_address(self):
        parts = [
            self.address_line1, self.address_line2, self.city,
            f"{self.state} {self.postal_code}".strip(), self.country,
        ]
        return ', '.join(part for part in parts if part)


class OrderItem(models.Model):
    """
    One line of an order.

    An order can span several shops, so each line carries its own vendor and
    its own fulfilment status - vendor A can ship while vendor B is still
    picking.
    """

    FULFILMENT_CHOICES = [
        ('pending', 'Pending'),
        ('packed', 'Packed'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    dress = models.ForeignKey(Dress, on_delete=models.SET_NULL, null=True, related_name='order_items')
    vendor = models.ForeignKey(
        'vendors.Vendor', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='order_items',
    )

    # Snapshotted so history survives catalogue edits.
    title = models.CharField(max_length=200)
    image_url = models.URLField(max_length=500, blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    size = models.CharField(max_length=10, blank=True)
    color = models.CharField(max_length=50, blank=True)

    fulfilment_status = models.CharField(
        max_length=12, choices=FULFILMENT_CHOICES, default='pending',
    )

    class Meta:
        indexes = [models.Index(fields=['vendor', 'fulfilment_status'])]

    def __str__(self):
        return f"{self.quantity} x {self.title}"

    @property
    def total_price(self):
        return self.price * self.quantity

    @property
    def shop_name(self):
        return self.vendor.shop_name if self.vendor else 'Divishaa Couture'
