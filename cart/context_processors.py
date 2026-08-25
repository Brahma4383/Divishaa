from .cart import Cart


def cart(request):
    """Expose the session cart to every template (header badge, drawer, totals)."""
    return {'cart': Cart(request)}
