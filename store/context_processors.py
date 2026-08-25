from django.conf import settings

from . import wishlist as wishlist_store
from .models import Category


def navigation(request):
    """Data every page needs: nav categories, wishlist badge and store constants."""
    return {
        'nav_categories': Category.objects.filter(is_active=True)[:8],
        'wishlist_count': wishlist_store.count(request.session),
        'wishlist_ids': wishlist_store.get_wishlist(request.session),
        'site_name': getattr(settings, 'SITE_NAME', 'Divishaa Couture'),
        'site_tagline': getattr(settings, 'SITE_TAGLINE', ''),
        'site_logo': getattr(settings, 'SITE_LOGO', ''),
        'site_logo_light': getattr(settings, 'SITE_LOGO_LIGHT', ''),
        'free_shipping_threshold': getattr(settings, 'FREE_SHIPPING_THRESHOLD', 150),
    }
