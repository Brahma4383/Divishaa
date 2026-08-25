"""
Populate the storefront with a realistic demo catalogue.

    python manage.py seed_store          # add anything missing
    python manage.py seed_store --fresh  # wipe the catalogue first
"""

from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from store.models import Category, Dress, DressVariant
from vendors.models import Vendor

U = "https://images.unsplash.com/photo-{}?auto=format&fit=crop&q=80&w=900"

CATEGORIES = [
    {
        'name': 'Evening Wear',
        'description': 'Floor-sweeping silhouettes for galas, weddings and long dinners.',
        'image_url': U.format('1566174053879-31528523f8ae'),
        'display_order': 1,
    },
    {
        'name': 'Summer Dresses',
        'description': 'Breathable linen and cotton cuts built for heat and holidays.',
        'image_url': U.format('1515372039744-b8f02a3ae446'),
        'display_order': 2,
    },
    {
        'name': 'Casual',
        'description': 'Easy everyday dresses that work from desk to dinner.',
        'image_url': U.format('1539008835657-9e8e9680c956'),
        'display_order': 3,
    },
    {
        'name': 'Office & Workwear',
        'description': 'Tailored, structured pieces with a sharp professional line.',
        'image_url': U.format('1591369822096-ffd140ec948f'),
        'display_order': 4,
    },
    {
        'name': 'Party',
        'description': 'Sequins, satin and short hems for nights that run late.',
        'image_url': U.format('1595777457583-95e059d581b8'),
        'display_order': 5,
    },
    {
        'name': 'Bridal',
        'description': 'Ivory, lace and silk for the ceremony and everything around it.',
        'image_url': U.format('1594552072238-b8a33785b261'),
        'display_order': 6,
    },
]

# (username, shop name, tagline, city, approved) - password for all demo shops
# is set below so you can sign in and try the dashboard immediately.
VENDORS = [
    ('divishaa_house', 'Divishaa Atelier',
     'The in-house label.', 'Bengaluru', True),
    ('gulmohar', 'Gulmohar Atelier',
     'Hand-embroidered occasion wear.', 'Jaipur', True),
    ('saltandsilk', 'Salt & Silk',
     'Bias-cut silk, made to order.', 'Goa', True),
    ('newthread', 'New Thread Studio',
     'Awaiting approval - nothing from this shop is visible yet.', 'Mumbai', False),
]

DEMO_PASSWORD = 'vendorpass123'

PALETTE = [
    ('Ivory', '#F5F1E8'),
    ('Noir', '#151515'),
    ('Blush', '#EFC3C6'),
    ('Crimson', '#B3182B'),
    ('Sage', '#9CAF88'),
    ('Midnight Blue', '#1F2A44'),
    ('Terracotta', '#C46A4A'),
    ('Champagne', '#E4CFA3'),
]

DRESSES = [
    # (title, category, price, sale_price, photo id, fabric, featured, new, colours, short)
    ('Aurelia Silk Slip Gown', 'Evening Wear', '289.00', '219.00', '1566174053879-31528523f8ae',
     '100% mulberry silk', True, True, ['Champagne', 'Noir'],
     'A bias-cut silk gown that moves with you and skims every line.'),
    ('Noir Velvet Column Dress', 'Evening Wear', '349.00', None, '1539008835657-9e8e9680c956',
     'Crushed velvet with satin lining', True, False, ['Noir', 'Midnight Blue'],
     'Deep velvet, a straight column cut and a slit that means business.'),
    ('Celeste Off-Shoulder Maxi', 'Evening Wear', '265.00', '198.00', '1515372039744-b8f02a3ae446',
     'Viscose crepe', False, True, ['Blush', 'Ivory'],
     'Off-shoulder neckline with a soft sweep hem for long evenings.'),
    ('Sienna Linen Midi', 'Summer Dresses', '129.00', None, '1496747611176-843222e1e57c',
     'Washed European linen', True, True, ['Terracotta', 'Ivory'],
     'Breathable linen with patch pockets and a relaxed tie waist.'),
    ('Amalfi Cotton Sundress', 'Summer Dresses', '109.00', '79.00', '1502716119720-b23a93e5fe1b',
     'Organic cotton poplin', False, True, ['Ivory', 'Sage'],
     'Light poplin, adjustable straps and a hem that catches the breeze.'),
    ('Marigold Tiered Maxi', 'Summer Dresses', '149.00', None, '1568252542512-9e4d4a2e1b6b',
     'Cotton voile', False, False, ['Champagne', 'Blush'],
     'Three soft tiers with a smocked bodice for easy sizing.'),
    ('Juniper Everyday Shirt Dress', 'Casual', '95.00', None, '1595777457583-95e059d581b8',
     'Cotton twill', True, False, ['Sage', 'Ivory'],
     'A button-through shirt dress that works with sneakers or heels.'),
    ('Wren Knit Sweater Dress', 'Casual', '119.00', '89.00', '1583496661160-fb5886a13d77',
     'Merino wool blend', False, False, ['Noir', 'Champagne'],
     'Ribbed merino with a soft roll neck for cold-weather layering.'),
    ('Olive Wrap Day Dress', 'Casual', '112.00', None, '1572804013309-59a88b7e92f1',
     'Tencel jersey', False, True, ['Sage', 'Terracotta'],
     'A true wrap that adjusts to your shape, in a fluid Tencel jersey.'),
    ('Harper Tailored Sheath', 'Office & Workwear', '175.00', None, '1591369822096-ffd140ec948f',
     'Stretch wool suiting', True, False, ['Midnight Blue', 'Noir'],
     'A sharp sheath with hidden stretch so it holds its shape all day.'),
    ('Vienna Belted Blazer Dress', 'Office & Workwear', '198.00', '159.00', '1594633312681-425c7b97ccd1',
     'Recycled poly crepe', False, True, ['Noir', 'Ivory'],
     'A double-breasted blazer dress with a removable leather-look belt.'),
    ('Rowan Pleated Midi', 'Office & Workwear', '145.00', None, '1487412720507-e7ab37603c6f',
     'Micro-pleated georgette', False, False, ['Midnight Blue', 'Champagne'],
     'Knife pleats that swing, paired with a clean high neckline.'),
    ('Ruby Sequin Mini', 'Party', '189.00', '132.00', '1571908598047-29b0ec6ba1f3',
     'Hand-sewn sequins on mesh', True, True, ['Crimson', 'Noir'],
     'Full sequin coverage on a stretch mesh base that actually moves.'),
    ('Luna Satin Cowl Dress', 'Party', '165.00', None, '1509631179647-0177331693ae',
     'Heavy satin', False, True, ['Champagne', 'Blush'],
     'A cowl neck front and low back in a satin with real weight to it.'),
    ('Isla Feather-Trim Mini', 'Party', '210.00', '168.00', '1518895949257-7621c3c786d7',
     'Crepe with ostrich feather trim', False, False, ['Noir', 'Blush'],
     'Feather cuffs on a clean crepe body - loud where it counts.'),
    ('Seraphine Lace Bridal Gown', 'Bridal', '899.00', None, '1594552072238-b8a33785b261',
     'Chantilly lace over silk', True, False, ['Ivory'],
     'Corded lace, covered buttons and a chapel train, made to order.'),
    ('Elodie Silk Reception Dress', 'Bridal', '429.00', '349.00', '1550639525-c97d455acf70',
     'Silk crepe de chine', False, True, ['Ivory', 'Champagne'],
     'A short reception dress for when the gown comes off and the party starts.'),
    ('Margot Ivory Slip', 'Bridal', '259.00', None, '1583391733956-6c78276477e2',
     'Silk charmeuse', False, False, ['Ivory', 'Blush'],
     'A minimalist bias slip for courthouse ceremonies and elopements.'),
]

SIZES = ['XS', 'S', 'M', 'L', 'XL']
STOCK_PATTERN = {'XS': 4, 'S': 9, 'M': 12, 'L': 7, 'XL': 3}


class Command(BaseCommand):
    help = "Seed the store with demo categories, dresses and size/colour variants."

    def add_arguments(self, parser):
        parser.add_argument(
            '--fresh', action='store_true',
            help='Delete existing categories and dresses before seeding.',
        )
        parser.add_argument(
            '--reassign', action='store_true',
            help='Spread existing products evenly across the approved demo shops.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options['fresh']:
            DressVariant.objects.all().delete()
            Dress.objects.all().delete()
            Category.objects.all().delete()
            self.stdout.write(self.style.WARNING('Existing catalogue removed.'))
            # Shops are kept: deleting them would take their order history too.

        colours = dict(PALETTE)

        # --- shops -------------------------------------------------------
        vendors = []
        for username, shop_name, tagline, city, approved in VENDORS:
            user, user_created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': f'{username}@divishaa.test',
                    'first_name': shop_name.split()[0],
                },
            )
            if user_created:
                user.set_password(DEMO_PASSWORD)
                user.save()

            profile = user.profile
            if profile.role != 'vendor':
                profile.role = 'vendor'
                profile.save(update_fields=['role'])

            vendor, _ = Vendor.objects.get_or_create(
                user=user,
                defaults={
                    'shop_name': shop_name,
                    'tagline': tagline,
                    'description': (
                        f'{shop_name} makes small runs of occasion wear, cut and finished '
                        f'in {city}. Every piece is checked by hand before it ships.'
                    ),
                    'contact_email': f'orders@{username}.test',
                    'city': city,
                    'state': 'India',
                    'country': 'India',
                    'is_approved': approved,
                },
            )
            vendors.append(vendor)

        # Only approved shops get products spread across them.
        sellable = [vendor for vendor in vendors if vendor.is_approved]

        category_map = {}
        for data in CATEGORIES:
            category, created = Category.objects.get_or_create(
                name=data['name'],
                defaults={
                    'description': data['description'],
                    'image_url': data['image_url'],
                    'display_order': data['display_order'],
                },
            )
            if not created:
                category.description = data['description']
                category.image_url = data['image_url']
                category.display_order = data['display_order']
                category.save()
            category_map[data['name']] = category

        created_count = 0
        for index, row in enumerate(DRESSES):
            (title, category_name, price, sale_price, photo,
             fabric, featured, new, colour_names, short) = row

            dress, created = Dress.objects.get_or_create(
                title=title,
                defaults={
                    'vendor': sellable[index % len(sellable)],
                    'category': category_map[category_name],
                    'description': (
                        f"{short} Cut and finished in small batches, the {title} is "
                        "designed to be worn for years rather than a single season. "
                        "Fully lined, with a concealed side zip and a hem you can take "
                        "up without losing the shape."
                    ),
                    'short_description': short,
                    'base_price': Decimal(price),
                    'sale_price': Decimal(sale_price) if sale_price else None,
                    'image_url': U.format(photo),
                    'fabric': fabric,
                    'care_instructions': (
                        'Dry clean recommended. Cool iron on the reverse. '
                        'Store on a padded hanger away from direct sunlight.'
                    ),
                    'is_featured': featured,
                    'is_new_arrival': new,
                },
            )
            if created:
                created_count += 1

            for colour_name in colour_names:
                for size in SIZES:
                    DressVariant.objects.get_or_create(
                        dress=dress,
                        color_name=colour_name,
                        size=size,
                        defaults={
                            'color_hex': colours.get(colour_name, '#000000'),
                            'stock_quantity': STOCK_PATTERN[size],
                        },
                    )

        if options['reassign'] and sellable:
            for index, dress in enumerate(Dress.objects.order_by('pk')):
                dress.vendor = sellable[index % len(sellable)]
                dress.save(update_fields=['vendor'])
            self.stdout.write(self.style.WARNING(
                f'Redistributed {Dress.objects.count()} products across '
                f'{len(sellable)} approved shops.'
            ))

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {len(vendors)} shops, {len(category_map)} categories, "
            f"{created_count} new dresses ({Dress.objects.count()} total, "
            f"{DressVariant.objects.count()} variants)."
        ))
        self.stdout.write(
            f"Demo vendor logins: "
            + ', '.join(username for username, *_ in VENDORS)
            + f" (password: {DEMO_PASSWORD})"
        )
