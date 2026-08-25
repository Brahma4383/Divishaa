"""
Session backed shopping cart.

The cart lives in ``request.session`` so guests can shop without an account.
Each line is keyed by ``"<dress_id>:<size>:<color>"`` which keeps a Medium Ivory
dress separate from a Large Noir one.
"""

from decimal import Decimal

from django.conf import settings

from store.models import Dress

CART_SESSION_ID = getattr(settings, 'CART_SESSION_ID', 'cart')
FREE_SHIPPING_THRESHOLD = Decimal(str(getattr(settings, 'FREE_SHIPPING_THRESHOLD', 150)))
SHIPPING_COST = Decimal(str(getattr(settings, 'STANDARD_SHIPPING_COST', 12)))
TAX_RATE = Decimal(str(getattr(settings, 'TAX_RATE', '0.08')))
MAX_QUANTITY = 10


def make_key(dress_id, size='', color=''):
    return f"{dress_id}:{size or ''}:{color or ''}"


class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(CART_SESSION_ID)
        if not isinstance(cart, dict):
            cart = self.session[CART_SESSION_ID] = {}
        self.cart = cart

    # ------------------------------------------------------------- mutations
    def add(self, dress, quantity=1, size='', color='', override_quantity=False):
        key = make_key(dress.id, size, color)
        quantity = max(1, min(int(quantity), MAX_QUANTITY))

        if key not in self.cart:
            self.cart[key] = {
                'dress_id': dress.id,
                'quantity': 0,
                'size': size or '',
                'color': color or '',
                'price': str(dress.current_price),
            }

        if override_quantity:
            self.cart[key]['quantity'] = quantity
        else:
            self.cart[key]['quantity'] = min(
                self.cart[key]['quantity'] + quantity, MAX_QUANTITY
            )

        # Always re-sync the price so sales are honoured.
        self.cart[key]['price'] = str(dress.current_price)
        self.save()
        return key

    def update(self, key, quantity):
        if key not in self.cart:
            return False
        quantity = int(quantity)
        if quantity <= 0:
            return self.remove(key)
        self.cart[key]['quantity'] = min(quantity, MAX_QUANTITY)
        self.save()
        return True

    def remove(self, key):
        if key in self.cart:
            del self.cart[key]
            self.save()
            return True
        return False

    def clear(self):
        self.session[CART_SESSION_ID] = {}
        self.cart = self.session[CART_SESSION_ID]
        self.save()

    def save(self):
        self.session[CART_SESSION_ID] = self.cart
        self.session.modified = True

    # ------------------------------------------------------------- read side
    def __iter__(self):
        """Yield each line with its Dress object attached."""
        dress_ids = {item['dress_id'] for item in self.cart.values()}
        # Dress.live means a product pulled by its vendor (or a suspended shop)
        # silently drops out of the bag instead of reaching checkout.
        dresses = {
            dress.id: dress
            for dress in Dress.live.filter(id__in=dress_ids).select_related('category', 'vendor')
        }

        stale_keys = []
        for key, item in list(self.cart.items()):
            dress = dresses.get(item['dress_id'])
            if dress is None:
                stale_keys.append(key)
                continue
            price = Decimal(item['price'])
            quantity = int(item['quantity'])
            yield {
                'key': key,
                'dress': dress,
                'quantity': quantity,
                'size': item.get('size', ''),
                'color': item.get('color', ''),
                'price': price,
                'total_price': price * quantity,
            }

        if stale_keys:
            for key in stale_keys:
                self.cart.pop(key, None)
            self.save()

    def __len__(self):
        return sum(int(item['quantity']) for item in self.cart.values())

    @property
    def items(self):
        return list(self)

    @property
    def is_empty(self):
        return len(self) == 0

    # ------------------------------------------------------------- totals
    @property
    def subtotal(self):
        return sum(
            (Decimal(item['price']) * int(item['quantity']) for item in self.cart.values()),
            Decimal('0.00'),
        )

    @property
    def shipping(self):
        if self.is_empty or self.subtotal >= FREE_SHIPPING_THRESHOLD:
            return Decimal('0.00')
        return SHIPPING_COST

    @property
    def tax(self):
        return (self.subtotal * TAX_RATE).quantize(Decimal('0.01'))

    @property
    def total(self):
        return (self.subtotal + self.shipping + self.tax).quantize(Decimal('0.01'))

    @property
    def free_shipping_remaining(self):
        remaining = FREE_SHIPPING_THRESHOLD - self.subtotal
        return remaining if remaining > 0 else Decimal('0.00')

    @property
    def free_shipping_progress(self):
        if FREE_SHIPPING_THRESHOLD <= 0:
            return 100
        progress = self.subtotal / FREE_SHIPPING_THRESHOLD * 100
        return int(min(Decimal('100'), progress))

    def as_dict(self):
        """Serialisable snapshot used by the AJAX endpoints."""
        return {
            'count': len(self),
            'subtotal': f"{self.subtotal:.2f}",
            'shipping': f"{self.shipping:.2f}",
            'tax': f"{self.tax:.2f}",
            'total': f"{self.total:.2f}",
            'free_shipping_remaining': f"{self.free_shipping_remaining:.2f}",
            'free_shipping_progress': self.free_shipping_progress,
            'items': [
                {
                    'key': item['key'],
                    'title': item['dress'].title,
                    'slug': item['dress'].slug,
                    'url': item['dress'].get_absolute_url(),
                    'image': item['dress'].display_image,
                    'size': item['size'],
                    'color': item['color'],
                    'quantity': item['quantity'],
                    'price': f"{item['price']:.2f}",
                    'total_price': f"{item['total_price']:.2f}",
                }
                for item in self
            ],
        }
