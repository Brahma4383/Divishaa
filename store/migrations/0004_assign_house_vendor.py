"""
Give every pre-marketplace product an owner.

Products created before vendors existed have ``vendor = NULL``, which the new
``Dress.live`` manager treats as not-for-sale. This creates one house shop and
hands it the orphans so the existing catalogue keeps working.
"""

from django.db import migrations

HOUSE_USERNAME = 'divishaa_house'
HOUSE_SHOP = 'Divishaa Atelier'


def assign_house_vendor(apps, schema_editor):
    Dress = apps.get_model('store', 'Dress')
    orphans = Dress.objects.filter(vendor__isnull=True)
    if not orphans.exists():
        return

    User = apps.get_model('auth', 'User')
    Vendor = apps.get_model('vendors', 'Vendor')
    Profile = apps.get_model('accounts', 'Profile')

    user, created = User.objects.get_or_create(
        username=HOUSE_USERNAME,
        defaults={
            'email': 'atelier@divishaa.test',
            'first_name': 'Divishaa',
            'last_name': 'Atelier',
            'is_active': False,          # placeholder account, not for signing in
            'password': '!',             # unusable password
        },
    )
    if created:
        # The post_save signal does not run under a historical model, so the
        # profile has to be created explicitly.
        Profile.objects.get_or_create(user=user, defaults={'role': 'vendor'})

    vendor, _ = Vendor.objects.get_or_create(
        user=user,
        defaults={
            'shop_name': HOUSE_SHOP,
            'slug': 'divishaa-atelier',
            'tagline': 'The in-house label.',
            'description': (
                'Pieces cut and finished in our own studio, alongside the '
                'independent designers on the marketplace.'
            ),
            'contact_email': 'atelier@divishaa.test',
            'city': 'Bengaluru',
            'state': 'Karnataka',
            'country': 'India',
            'is_approved': True,
            'is_active': True,
        },
    )

    orphans.update(vendor=vendor)


def unassign_house_vendor(apps, schema_editor):
    Dress = apps.get_model('store', 'Dress')
    Vendor = apps.get_model('vendors', 'Vendor')

    vendor = Vendor.objects.filter(slug='divishaa-atelier').first()
    if vendor:
        Dress.objects.filter(vendor=vendor).update(vendor=None)


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0003_dress_vendor_alter_category_image_and_more'),
        ('vendors', '0001_initial'),
        ('accounts', '0002_profile_role_alter_profile_avatar'),
    ]

    operations = [
        migrations.RunPython(assign_house_vendor, unassign_house_vendor),
    ]
