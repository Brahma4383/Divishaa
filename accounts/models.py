from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver

from store.uploads import avatar_path, validate_image_extension, validate_image_size


class Profile(models.Model):
    """Extra customer details attached to the built-in User."""

    CUSTOMER = 'customer'
    VENDOR = 'vendor'
    ROLE_CHOICES = [
        (CUSTOMER, 'Customer'),
        (VENDOR, 'Vendor'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(
        max_length=10, choices=ROLE_CHOICES, default=CUSTOMER,
        help_text='Vendors get a dashboard and can list products; customers only buy.',
    )
    phone = models.CharField(max_length=30, blank=True)
    address_line1 = models.CharField('Address', max_length=200, blank=True)
    address_line2 = models.CharField('Apartment, suite (optional)', max_length=200, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField('State / Province', max_length=100, blank=True)
    postal_code = models.CharField('Postal code', max_length=20, blank=True)
    country = models.CharField(max_length=100, blank=True, default='India')
    avatar = models.ImageField(
        upload_to=avatar_path, blank=True, null=True,
        validators=[validate_image_extension, validate_image_size],
    )
    newsletter_opt_in = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Profile for {self.user.username}"

    @property
    def full_address(self):
        parts = [
            self.address_line1, self.address_line2, self.city,
            f"{self.state} {self.postal_code}".strip(), self.country,
        ]
        return ', '.join(part for part in parts if part.strip())

    @property
    def has_address(self):
        return bool(self.address_line1 and self.city)

    @property
    def initials(self):
        name = self.user.get_full_name() or self.user.username
        return ''.join(part[0].upper() for part in name.split()[:2]) or 'U'

    @property
    def is_vendor(self):
        """True once the seller has a shop record, approved or not."""
        return self.role == self.VENDOR and hasattr(self.user, 'vendor')

    @property
    def shop(self):
        return getattr(self.user, 'vendor', None)


@receiver(post_save, sender=User)
def create_or_update_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)
    else:
        Profile.objects.get_or_create(user=instance)
