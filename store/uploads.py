"""
Upload paths and image validation.

Everything uploaded through the site lands under MEDIA_ROOT (``media/`` in the
project root). Files are filed per vendor so one shop's imagery never collides
with another's, and the stored name is randomised so the original filename can
never be used to guess or overwrite a neighbour's file.
"""

import os
import uuid

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.template.defaultfilters import filesizeformat

MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MB
ALLOWED_IMAGE_EXTENSIONS = ['jpg', 'jpeg', 'png', 'webp', 'avif']

validate_image_extension = FileExtensionValidator(
    allowed_extensions=ALLOWED_IMAGE_EXTENSIONS,
    message='Use a JPG, PNG, WebP or AVIF image.',
)


def validate_image_size(image):
    """Reject oversized uploads before they reach disk storage."""
    if image and image.size > MAX_IMAGE_SIZE:
        raise ValidationError(
            f"Image is {filesizeformat(image.size)}. "
            f"Please keep uploads under {filesizeformat(MAX_IMAGE_SIZE)}."
        )


def _safe_name(filename):
    extension = os.path.splitext(filename)[1].lower()
    if extension.lstrip('.') not in ALLOWED_IMAGE_EXTENSIONS:
        extension = '.jpg'
    return f"{uuid.uuid4().hex[:14]}{extension}"


def _vendor_slug(vendor):
    return vendor.slug if vendor is not None else 'unassigned'


def dress_image_path(instance, filename):
    """media/dresses/<vendor-slug>/<random>.<ext>"""
    vendor = getattr(instance, 'vendor', None)
    return f"dresses/{_vendor_slug(vendor)}/{_safe_name(filename)}"


def variant_image_path(instance, filename):
    """media/dresses/<vendor-slug>/variants/<random>.<ext>"""
    dress = getattr(instance, 'dress', None)
    vendor = getattr(dress, 'vendor', None) if dress else None
    return f"dresses/{_vendor_slug(vendor)}/variants/{_safe_name(filename)}"


def category_image_path(instance, filename):
    """media/categories/<random>.<ext>"""
    return f"categories/{_safe_name(filename)}"


def vendor_logo_path(instance, filename):
    """media/vendors/<vendor-slug>/logo-<random>.<ext>"""
    return f"vendors/{instance.slug or 'new'}/logo-{_safe_name(filename)}"


def vendor_banner_path(instance, filename):
    """media/vendors/<vendor-slug>/banner-<random>.<ext>"""
    return f"vendors/{instance.slug or 'new'}/banner-{_safe_name(filename)}"


def avatar_path(instance, filename):
    """media/avatars/<random>.<ext>"""
    return f"avatars/{_safe_name(filename)}"
