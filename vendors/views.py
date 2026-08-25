from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from cart.models import Order, OrderItem
from store.models import Category, Dress

from .decorators import vendor_account_required, vendor_required
from .forms import (
    DressForm,
    DressVariantFormSet,
    VendorProfileForm,
    VendorSignupForm,
)
from .models import Vendor

PAGE_SIZE = 12


# ---------------------------------------------------------------------------
# Becoming a vendor
# ---------------------------------------------------------------------------
def vendor_register_view(request):
    """
    A shopper opens a shop. Staff approve it before it goes live.

    The page itself is public - it is linked from the footer as marketing - but
    the form only appears once someone is signed in.
    """
    if not request.user.is_authenticated:
        if request.method == 'POST':
            return redirect_to_login(request.get_full_path(), reverse('login'))
        return render(request, 'vendors/register.html', {'form': None})

    existing = getattr(request.user, 'vendor', None)
    if existing:
        return redirect('vendor_dashboard' if existing.is_live else 'vendor_pending')

    form = VendorSignupForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        vendor = form.save(commit=False)
        vendor.user = request.user
        if not vendor.contact_email:
            vendor.contact_email = request.user.email
        vendor.save()

        profile = request.user.profile
        profile.role = profile.VENDOR
        profile.save(update_fields=['role'])

        messages.success(
            request,
            'Your shop has been created. We will review it and email you once it is approved.',
        )
        return redirect('vendor_pending')

    return render(request, 'vendors/register.html', {'form': form})


@vendor_account_required
def vendor_pending_view(request):
    """Holding page for shops that are not approved (or have been suspended)."""
    if request.vendor.is_live:
        return redirect('vendor_dashboard')
    return render(request, 'vendors/pending.html', {'vendor': request.vendor})


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@vendor_required
def dashboard_view(request):
    vendor = request.vendor
    products = Dress.objects.filter(vendor=vendor)
    totals = vendor.sales_totals()

    recent_items = (
        OrderItem.objects
        .filter(vendor=vendor)
        .select_related('order', 'dress')
        .order_by('-order__created_at')[:6]
    )

    context = {
        'vendor': vendor,
        'product_count': products.count(),
        'live_count': products.filter(is_available=True).count(),
        'draft_count': products.filter(is_available=False).count(),
        'out_of_stock_count': vendor.out_of_stock_count,
        'totals': totals,
        'pending_items': OrderItem.objects.filter(vendor=vendor, fulfilment_status='pending').count(),
        'recent_items': recent_items,
        'top_products': (
            products
            .annotate(sold=Sum('order_items__quantity'))
            .filter(sold__isnull=False)
            .order_by('-sold')[:5]
        ),
        'active_tab': 'dashboard',
    }
    return render(request, 'vendors/dashboard.html', context)


# ---------------------------------------------------------------------------
# Products
# ---------------------------------------------------------------------------
@vendor_required
def product_list_view(request):
    """Every product owned by this shop - drafts included."""
    products = (
        Dress.objects
        .filter(vendor=request.vendor)
        .select_related('category')
        .prefetch_related('variants')
        .annotate(stock=Sum('variants__stock_quantity'))
    )

    query = request.GET.get('q', '').strip()
    if query:
        products = products.filter(Q(title__icontains=query) | Q(category__name__icontains=query))

    status = request.GET.get('status')
    if status == 'live':
        products = products.filter(is_available=True)
    elif status == 'draft':
        products = products.filter(is_available=False)
    elif status == 'sale':
        products = products.filter(sale_price__isnull=False)
    elif status == 'out':
        products = products.filter(Q(stock=0) | Q(stock__isnull=True))

    page = Paginator(products, PAGE_SIZE).get_page(request.GET.get('page', 1))

    return render(request, 'vendors/products.html', {
        'vendor': request.vendor,
        'page_obj': page,
        'products': page.object_list,
        'query': query,
        'status': status or '',
        'active_tab': 'products',
    })


@vendor_required
def product_create_view(request):
    form = DressForm(request.POST or None, request.FILES or None)
    formset = DressVariantFormSet(request.POST or None, request.FILES or None, instance=Dress())

    if request.method == 'POST' and form.is_valid():
        dress = form.save(commit=False)
        dress.vendor = request.vendor
        # Bind the formset to the saved instance so variant images know the shop.
        formset = DressVariantFormSet(request.POST, request.FILES, instance=dress)
        if formset.is_valid():
            dress.save()
            formset.instance = dress
            formset.save()
            messages.success(request, f'"{dress.title}" has been added to your shop.')
            return redirect('vendor_products')

    return render(request, 'vendors/product_form.html', {
        'vendor': request.vendor,
        'form': form,
        'formset': formset,
        'categories': Category.objects.filter(is_active=True),
        'is_edit': False,
        'active_tab': 'products',
    })


@vendor_required
def product_edit_view(request, pk):
    # Scoping the lookup to the vendor is what stops one shop editing another's.
    dress = get_object_or_404(Dress, pk=pk, vendor=request.vendor)

    form = DressForm(request.POST or None, request.FILES or None, instance=dress)
    formset = DressVariantFormSet(request.POST or None, request.FILES or None, instance=dress)

    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        form.save()
        formset.save()
        messages.success(request, f'"{dress.title}" has been updated.')
        return redirect('vendor_products')

    return render(request, 'vendors/product_form.html', {
        'vendor': request.vendor,
        'form': form,
        'formset': formset,
        'dress': dress,
        'is_edit': True,
        'active_tab': 'products',
    })


@vendor_required
def product_delete_view(request, pk):
    dress = get_object_or_404(Dress, pk=pk, vendor=request.vendor)

    if request.method == 'POST':
        title = dress.title
        dress.delete()
        messages.success(request, f'"{title}" has been removed from your shop.')
        return redirect('vendor_products')

    return render(request, 'vendors/product_delete.html', {
        'vendor': request.vendor,
        'dress': dress,
        'active_tab': 'products',
    })


@vendor_required
@require_POST
def product_toggle_view(request, pk):
    """Publish / unpublish without opening the full form."""
    dress = get_object_or_404(Dress, pk=pk, vendor=request.vendor)
    dress.is_available = not dress.is_available
    dress.save(update_fields=['is_available'])

    state = 'published' if dress.is_available else 'moved to drafts'
    messages.success(request, f'"{dress.title}" {state}.')
    return redirect(request.META.get('HTTP_REFERER') or 'vendor_products')


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------
@vendor_required
def order_list_view(request):
    """Orders containing at least one line from this shop."""
    items = (
        OrderItem.objects
        .filter(vendor=request.vendor)
        .select_related('order')
    )

    status = request.GET.get('status')
    if status:
        items = items.filter(fulfilment_status=status)

    order_ids = items.values_list('order_id', flat=True).distinct()
    orders = (
        Order.objects
        .filter(id__in=list(order_ids))
        .prefetch_related('items')
        .order_by('-created_at')
    )

    page = Paginator(orders, 10).get_page(request.GET.get('page', 1))

    # Attach only this vendor's lines to each order so totals stay honest.
    for order in page.object_list:
        order.vendor_items = [item for item in order.items.all() if item.vendor_id == request.vendor.id]
        order.vendor_total = sum((item.total_price for item in order.vendor_items), Decimal('0.00'))

    return render(request, 'vendors/orders.html', {
        'vendor': request.vendor,
        'page_obj': page,
        'orders': page.object_list,
        'status': status or '',
        'statuses': OrderItem.FULFILMENT_CHOICES,
        'active_tab': 'orders',
    })


@vendor_required
def order_detail_view(request, number):
    order = get_object_or_404(Order.objects.prefetch_related('items'), number=number)

    # Filter in Python rather than joining, so an order holding several of this
    # vendor's lines cannot yield duplicate rows.
    vendor_items = [item for item in order.items.all() if item.vendor_id == request.vendor.id]
    if not vendor_items:
        raise Http404('No lines from your shop on that order.')

    vendor_total = sum((item.total_price for item in vendor_items), Decimal('0.00'))

    return render(request, 'vendors/order_detail.html', {
        'vendor': request.vendor,
        'order': order,
        'vendor_items': vendor_items,
        'vendor_total': vendor_total,
        'statuses': OrderItem.FULFILMENT_CHOICES,
        'active_tab': 'orders',
    })


@vendor_required
@require_POST
def order_item_status_view(request, item_id):
    item = get_object_or_404(OrderItem, pk=item_id, vendor=request.vendor)
    new_status = request.POST.get('fulfilment_status')

    valid = dict(OrderItem.FULFILMENT_CHOICES)
    if new_status not in valid:
        messages.error(request, 'That is not a valid status.')
    else:
        item.fulfilment_status = new_status
        item.save(update_fields=['fulfilment_status'])
        messages.success(request, f'"{item.title}" marked {valid[new_status].lower()}.')

    return redirect(request.META.get('HTTP_REFERER') or 'vendor_orders')


# ---------------------------------------------------------------------------
# Shop settings
# ---------------------------------------------------------------------------
@vendor_account_required
def shop_settings_view(request):
    form = VendorProfileForm(
        request.POST or None, request.FILES or None, instance=request.vendor,
    )

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Shop details updated.')
        return redirect('vendor_settings')

    return render(request, 'vendors/settings.html', {
        'vendor': request.vendor,
        'form': form,
        'active_tab': 'settings',
    })


# ---------------------------------------------------------------------------
# Public shop page
# ---------------------------------------------------------------------------
def boutique_view(request, slug):
    """The customer-facing page for a single shop."""
    vendor = get_object_or_404(Vendor, slug=slug, is_approved=True, is_active=True)

    products = (
        Dress.live
        .filter(vendor=vendor)
        .select_related('category')
        .prefetch_related('variants', 'reviews')
    )

    sort = request.GET.get('sort')
    if sort == 'price_low':
        products = products.order_by('base_price')
    elif sort == 'price_high':
        products = products.order_by('-base_price')
    elif sort == 'name':
        products = products.order_by('title')

    page = Paginator(products, PAGE_SIZE).get_page(request.GET.get('page', 1))

    return render(request, 'vendors/boutique.html', {
        'vendor': vendor,
        'page_obj': page,
        'dresses': page.object_list,
        'total_results': page.paginator.count,
        'categories': (
            Category.objects
            .filter(dresses__vendor=vendor, dresses__is_available=True)
            .annotate(total=Count('dresses'))
            .distinct()
        ),
        'active_sort': sort or '',
    })


def boutique_directory_view(request):
    """A browsable list of every approved shop."""
    vendors = (
        Vendor.objects
        .filter(is_approved=True, is_active=True)
        .annotate(
            total_products=Count(
                'dresses', filter=Q(dresses__is_available=True), distinct=True,
            ),
        )
        .filter(total_products__gt=0)
    )

    query = request.GET.get('q', '').strip()
    if query:
        vendors = vendors.filter(
            Q(shop_name__icontains=query)
            | Q(tagline__icontains=query)
            | Q(description__icontains=query)
        )

    return render(request, 'vendors/directory.html', {
        'vendors': vendors,
        'query': query,
    })
