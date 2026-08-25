from decimal import Decimal, InvalidOperation

from django import template
from django.http import QueryDict

register = template.Library()


def _current_params(context):
    """A mutable copy of the request querystring (empty when there is none)."""
    request = context.get('request')
    if request is None:
        return QueryDict(mutable=True)
    return request.GET.copy()


@register.simple_tag(takes_context=True)
def query_transform(context, **kwargs):
    """
    Rebuild the current querystring with ``kwargs`` applied.

    Usage: ``<a href="?{% query_transform page=2 %}">`` keeps every active
    filter while changing only the page.
    """
    params = _current_params(context)
    for key, value in kwargs.items():
        if value in (None, ''):
            params.pop(key, None)
        else:
            params[key] = value
    if 'page' not in kwargs:
        # Changing a filter should always send the shopper back to page one.
        params.pop('page', None)
    return params.urlencode()


@register.simple_tag(takes_context=True)
def query_toggle(context, key, value):
    """Toggle one value of a multi-value filter (categories, sizes, colors)."""
    params = _current_params(context)
    existing = params.getlist(key)
    value = str(value)
    if value in existing:
        existing.remove(value)
    else:
        existing.append(value)
    params.setlist(key, existing)
    params.pop('page', None)
    return params.urlencode()


@register.filter
def money(value):
    """Render a price with two decimals and thousands separators."""
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return value
    return f"{amount:,.2f}"


@register.filter
def stars(rating):
    """Return five booleans so a template can loop over filled/empty stars."""
    try:
        rating = float(rating or 0)
    except (ValueError, TypeError):
        rating = 0
    return [index <= rating for index in range(1, 6)]


@register.filter
def in_list(value, raw_list):
    """``{% if dress.id|in_list:wishlist_ids %}`` style membership test."""
    if raw_list is None:
        return False
    try:
        return value in raw_list
    except TypeError:
        return False


@register.filter
def field_errors(field):
    return ' '.join(str(error) for error in field.errors)


@register.simple_tag
def progress_percent(current, target):
    """Percentage used by the free-shipping progress bar."""
    try:
        current = float(current or 0)
        target = float(target or 0)
    except (ValueError, TypeError):
        return 0
    if target <= 0:
        return 100
    return min(100, round(current / target * 100))
