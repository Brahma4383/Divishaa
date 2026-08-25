from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST

from store.emails import send_order_invoice
from store.models import Dress

from .cart import Cart
from .forms import CheckoutForm
from .models import Order, OrderItem


def _is_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


def _cart_response(request, cart, message, status=200):
    """Either a JSON snapshot (AJAX) or a redirect back to where we came from."""
    if _is_ajax(request):
        payload = cart.as_dict()
        payload['message'] = message
        payload['drawer_html'] = render_to_string(
            'cart/partials/mini_cart.html', {'cart': cart}, request=request,
        )
        return JsonResponse(payload, status=status)

    messages.success(request, message)
    return redirect(request.META.get('HTTP_REFERER') or 'cart_detail')


# ---------------------------------------------------------------------------
# Cart pages and mutations
# ---------------------------------------------------------------------------
def cart_detail_view(request):
    cart = Cart(request)
    suggestions = (
        Dress.live
        .exclude(id__in=[item['dress'].id for item in cart])
        .select_related('category')[:4]
    )
    return render(request, 'cart/cart_detail.html', {
        'cart': cart,
        'suggestions': suggestions,
    })


@require_POST
def cart_add_view(request, dress_id):
    cart = Cart(request)
    # Dress.live keeps unpublished products and unapproved shops out of the bag.
    dress = get_object_or_404(Dress.live, id=dress_id)

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        quantity = 1

    size = (request.POST.get('size') or '').strip()
    color = (request.POST.get('color') or '').strip()
    override = request.POST.get('override') in ('1', 'true', 'True')

    cart.add(dress, quantity=quantity, size=size, color=color, override_quantity=override)
    return _cart_response(request, cart, f'{dress.title} added to your bag.')


@require_POST
def cart_update_view(request):
    cart = Cart(request)
    key = request.POST.get('key', '')
    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        quantity = 1

    updated = cart.update(key, quantity)
    message = 'Bag updated.' if updated else 'That item is no longer in your bag.'
    return _cart_response(request, cart, message)


@require_POST
def cart_remove_view(request):
    cart = Cart(request)
    cart.remove(request.POST.get('key', ''))
    return _cart_response(request, cart, 'Item removed from your bag.')


@require_POST
def cart_clear_view(request):
    cart = Cart(request)
    cart.clear()
    return _cart_response(request, cart, 'Your bag is now empty.')


def cart_data_view(request):
    """Read-only JSON snapshot used to hydrate the header badge and drawer."""
    cart = Cart(request)
    payload = cart.as_dict()
    payload['drawer_html'] = render_to_string(
        'cart/partials/mini_cart.html', {'cart': cart}, request=request,
    )
    return JsonResponse(payload)


# ---------------------------------------------------------------------------
# Checkout
# ---------------------------------------------------------------------------
def checkout_view(request):
    cart = Cart(request)
    if cart.is_empty:
        messages.info(request, 'Your bag is empty - add a dress before checking out.')
        return redirect('shop_all')

    initial = {}
    if request.user.is_authenticated:
        initial = {
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'email': request.user.email,
        }
        profile = getattr(request.user, 'profile', None)
        if profile:
            initial.update({
                'phone': profile.phone,
                'address_line1': profile.address_line1,
                'address_line2': profile.address_line2,
                'city': profile.city,
                'state': profile.state,
                'postal_code': profile.postal_code,
                'country': profile.country or 'India',
            })

    form = CheckoutForm(request.POST or None, initial=initial)

    if request.method == 'POST' and form.is_valid():
        order = form.save(commit=False)
        if request.user.is_authenticated:
            order.user = request.user
        order.subtotal = cart.subtotal
        order.shipping_cost = cart.shipping
        order.tax = cart.tax
        order.total = cart.total
        order.status = 'paid' if order.payment_method != 'cod' else 'pending'
        order.save()

        for item in cart:
            OrderItem.objects.create(
                order=order,
                dress=item['dress'],
                # Snapshot the vendor so the line stays routable even if the
                # product is later deleted from the catalogue.
                vendor=item['dress'].vendor,
                title=item['dress'].title,
                image_url=item['dress'].display_image,
                price=item['price'],
                quantity=item['quantity'],
                size=item['size'],
                color=item['color'],
            )

        cart.clear()
        # The order is confirmed at this point - bill the customer by email.
        send_order_invoice(order)
        request.session['recent_order'] = order.number
        messages.success(request, f'Order {order.number} confirmed. Thank you!')
        return redirect('order_complete', number=order.number)

    return render(request, 'cart/checkout.html', {'cart': cart, 'form': form})


def order_complete_view(request, number):
    order = get_object_or_404(Order.objects.prefetch_related('items'), number=number)

    # Guests may only see the order they just placed; owners can always see theirs.
    owned = request.user.is_authenticated and order.user_id == request.user.id
    just_placed = request.session.get('recent_order') == order.number
    if not (owned or just_placed):
        messages.error(request, 'Sign in to view that order.')
        return redirect('login')

    return render(request, 'cart/order_complete.html', {'order': order})
