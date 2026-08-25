from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db.models import Count, Max, Min, Prefetch, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST

from django.conf import settings

from . import wishlist as wishlist_store
from .emails import send_contact_enquiry
from .forms import ContactForm, NewsletterForm, ReviewForm
from .models import Category, Dress, DressVariant, NewsletterSubscriber

PAGE_SIZE = 12

SORT_OPTIONS = [
    ('featured', 'Featured'),
    ('newest', 'Newest first'),
    ('price_low', 'Price: low to high'),
    ('price_high', 'Price: high to low'),
    ('name', 'Alphabetical'),
    ('rating', 'Top rated'),
]

SORT_MAP = {
    'featured': ('-is_featured', '-created_at'),
    'newest': ('-created_at',),
    'price_low': ('base_price',),
    'price_high': ('-base_price',),
    'name': ('title',),
    'rating': ('-review_total', '-created_at'),
}


# ---------------------------------------------------------------------------
# Shared query helpers
# ---------------------------------------------------------------------------
def base_queryset():
    """
    Everything a shopper may see: published products from approved, active shops.
    ``Dress.live`` enforces that - never swap it for ``Dress.objects`` here.
    """
    return (
        Dress.live
        .select_related('category', 'vendor')
        .prefetch_related('variants', 'reviews')
    )


def _decimal_or_none(raw):
    if not raw:
        return None
    try:
        return Decimal(str(raw))
    except (InvalidOperation, ValueError, TypeError):
        return None


def apply_filters(request, queryset):
    """
    Apply every storefront filter present in the querystring.
    Shared by the shop pages and the JSON/HTML filter endpoints.
    """
    params = request.GET

    query = params.get('q', '').strip()
    if query:
        queryset = queryset.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(short_description__icontains=query)
            | Q(fabric__icontains=query)
            | Q(category__name__icontains=query)
        )

    categories = [value for value in params.getlist('category') if value]
    if categories:
        queryset = queryset.filter(
            Q(category__slug__in=categories) | Q(category__name__in=categories)
        )

    # Legacy ?type= shortcut used by the apparel tabs.
    type_filter = params.get('type')
    if type_filter:
        queryset = queryset.filter(
            Q(category__slug__iexact=type_filter) | Q(category__name__iexact=type_filter)
        )

    sizes = [value.upper() for value in params.getlist('size') if value]
    if sizes:
        queryset = queryset.filter(variants__size__in=sizes)

    colors = [value for value in params.getlist('color') if value]
    if colors:
        color_filter = Q()
        for color in colors:
            color_filter |= Q(variants__color_name__icontains=color)
        queryset = queryset.filter(color_filter)

    min_price = _decimal_or_none(params.get('min_price'))
    if min_price is not None:
        queryset = queryset.filter(base_price__gte=min_price)

    max_price = _decimal_or_none(params.get('max_price'))
    if max_price is not None:
        queryset = queryset.filter(base_price__lte=max_price)

    if params.get('on_sale') in ('1', 'true', 'on'):
        queryset = queryset.filter(sale_price__isnull=False)

    if params.get('new') in ('1', 'true', 'on'):
        queryset = queryset.filter(is_new_arrival=True)

    sort = params.get('sort', 'featured')
    if sort not in SORT_MAP:
        sort = 'featured'
    if sort == 'rating':
        queryset = queryset.annotate(review_total=Count('reviews'))
    queryset = queryset.order_by(*SORT_MAP[sort])

    return queryset.distinct()


def paginate(request, queryset, per_page=PAGE_SIZE):
    paginator = Paginator(queryset, per_page)
    page_number = request.GET.get('page', 1)
    try:
        return paginator.page(page_number)
    except PageNotAnInteger:
        return paginator.page(1)
    except EmptyPage:
        return paginator.page(paginator.num_pages)


def filter_sidebar_context():
    """Everything the filter sidebar needs to render its options."""
    price_range = Dress.live.aggregate(low=Min('base_price'), high=Max('base_price'))
    colors = (
        DressVariant.objects
        .filter(dress__in=Dress.live.all())
        .values('color_name', 'color_hex')
        .annotate(total=Count('id'))
        .order_by('color_name')
    )
    return {
        'all_categories': Category.objects.filter(is_active=True).annotate(
            total=Count('dresses', filter=Q(
                dresses__is_available=True,
                dresses__vendor__is_approved=True,
                dresses__vendor__is_active=True,
            )),
        ),
        'all_sizes': DressVariant.SIZE_CHOICES,
        'all_colors': colors,
        'price_floor': int(price_range['low'] or 0),
        'price_ceiling': int(price_range['high'] or 500) + 1,
        'sort_options': SORT_OPTIONS,
    }


def listing_context(request, queryset, **extra):
    page_obj = paginate(request, queryset)
    context = {
        'page_obj': page_obj,
        'dresses': page_obj.object_list,
        'paginator': page_obj.paginator,
        'total_results': page_obj.paginator.count,
        'active_sort': request.GET.get('sort', 'featured'),
        'query': request.GET.get('q', '').strip(),
        'selected_categories': request.GET.getlist('category'),
        'selected_sizes': [value.upper() for value in request.GET.getlist('size')],
        'selected_colors': request.GET.getlist('color'),
        'min_price': request.GET.get('min_price', ''),
        'max_price': request.GET.get('max_price', ''),
    }
    context.update(filter_sidebar_context())
    context.update(extra)
    return context


# ---------------------------------------------------------------------------
# Storefront pages
# ---------------------------------------------------------------------------
def home_view(request):
    dresses = base_queryset()
    featured = list(dresses.filter(is_featured=True)[:8])
    if not featured:
        featured = list(dresses[:8])

    context = {
        'featured_dresses': featured,
        'new_arrivals': dresses.filter(is_new_arrival=True)[:4] or dresses[:4],
        'sale_dresses': dresses.filter(sale_price__isnull=False)[:4],
        'categories': Category.objects.filter(is_active=True).annotate(
            total=Count('dresses', filter=Q(dresses__is_available=True)),
        )[:6],
        'newsletter_form': NewsletterForm(),
    }
    return render(request, 'home.html', context)


def shop_all_view(request):
    queryset = apply_filters(request, base_queryset())
    context = listing_context(
        request, queryset,
        page_title='Shop All',
        page_subtitle='Every dress in the collection, filtered your way.',
    )
    return render(request, 'shop_all.html', context)


def new_arrivals_view(request):
    queryset = base_queryset().filter(is_new_arrival=True)
    if not queryset.exists():
        queryset = base_queryset()
    queryset = apply_filters(request, queryset)
    context = listing_context(
        request, queryset,
        page_title='New Arrivals',
        page_subtitle='Fresh off the atelier floor, updated every week.',
        listing_scope='new',
    )
    return render(request, 'new_arrivals.html', context)


def sale_view(request):
    queryset = apply_filters(request, base_queryset().filter(sale_price__isnull=False))
    context = listing_context(
        request, queryset,
        page_title='Sale',
        page_subtitle='End-of-season pieces, marked down while stock lasts.',
        listing_scope='sale',
    )
    return render(request, 'sale.html', context)


def categories_view(request):
    categories = Category.objects.filter(is_active=True).annotate(
        total=Count('dresses', filter=Q(dresses__is_available=True)),
    ).prefetch_related(
        Prefetch('dresses', queryset=base_queryset()[:4], to_attr='preview_dresses'),
    )
    return render(request, 'categories.html', {'categories': categories})


def category_detail_view(request, slug):
    category = get_object_or_404(Category, slug=slug, is_active=True)
    queryset = apply_filters(request, base_queryset().filter(category=category))
    context = listing_context(
        request, queryset,
        category=category,
        page_title=category.name,
        page_subtitle=category.description or 'Curated pieces from this collection.',
        listing_scope=f'category:{category.slug}',
    )
    return render(request, 'category_detail.html', context)


def apparel_view(request):
    """
    Apparel listing. Supports the historical ``?type=`` shortcut alongside the
    full filter set used everywhere else.
    """
    queryset = apply_filters(request, base_queryset())

    context = listing_context(
        request, queryset,
        active_filter=request.GET.get('type'),
        page_title='Apparel',
        page_subtitle='Dresses, separates and everything in between.',
    )
    return render(request, 'apparel.html', context)


def search_view(request):
    queryset = apply_filters(request, base_queryset())
    query = request.GET.get('q', '').strip()
    context = listing_context(
        request, queryset,
        page_title=f'Results for "{query}"' if query else 'Search',
        page_subtitle='Search across the whole collection.',
        is_search=True,
    )
    return render(request, 'search.html', context)


def dress_detail_view(request, slug):
    dress = get_object_or_404(
        Dress.live.select_related('category', 'vendor').prefetch_related('variants', 'reviews__user'),
        slug=slug,
    )
    related = (
        base_queryset()
        .filter(category=dress.category)
        .exclude(pk=dress.pk)[:4]
    )
    if related.count() < 4:
        related = base_queryset().exclude(pk=dress.pk)[:4]

    user_review = None
    if request.user.is_authenticated:
        user_review = dress.reviews.filter(user=request.user).first()

    context = {
        'dress': dress,
        'related_dresses': related,
        'review_form': ReviewForm(instance=user_review),
        'user_review': user_review,
        'in_wishlist': dress.id in wishlist_store.get_wishlist(request.session),
    }
    return render(request, 'detail.html', context)


@login_required
@require_POST
def add_review_view(request, slug):
    dress = get_object_or_404(Dress, slug=slug)
    existing = dress.reviews.filter(user=request.user).first()
    form = ReviewForm(request.POST, instance=existing)
    if form.is_valid():
        review = form.save(commit=False)
        review.dress = dress
        review.user = request.user
        review.save()
        messages.success(request, 'Thanks! Your review is live.')
    else:
        messages.error(request, 'Please check your review and try again.')
    return redirect('dress_detail', slug=dress.slug)


# ---------------------------------------------------------------------------
# Wishlist
# ---------------------------------------------------------------------------
def wishlist_view(request):
    ids = wishlist_store.get_wishlist(request.session)
    dresses = base_queryset().filter(id__in=ids)
    return render(request, 'wishlist.html', {'dresses': dresses})


@require_POST
def wishlist_toggle_view(request):
    dress_id = request.POST.get('dress_id')
    dress = get_object_or_404(Dress, pk=dress_id)
    saved = wishlist_store.toggle(request.session, dress.id)

    payload = {
        'saved': saved,
        'count': wishlist_store.count(request.session),
        'message': f'{dress.title} {"saved to" if saved else "removed from"} your wishlist.',
    }
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse(payload)

    messages.success(request, payload['message'])
    return redirect(request.META.get('HTTP_REFERER', 'wishlist'))


@require_POST
def wishlist_clear_view(request):
    wishlist_store.clear(request.session)
    messages.info(request, 'Wishlist cleared.')
    return redirect('wishlist')


# ---------------------------------------------------------------------------
# Content pages
# ---------------------------------------------------------------------------
def about_view(request):
    return render(request, 'about.html')


def contact_view(request):
    """
    Enquiries are emailed to the shop owner - nothing is stored in the database.
    """
    form = ContactForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        if send_contact_enquiry(form.cleaned_data, request=request):
            messages.success(
                request, 'Message sent. We reply within one business day.',
            )
            return redirect('contact')

        # The mail server refused it; keep what they typed so nothing is lost.
        messages.error(
            request,
            'Sorry, we could not send that just now. Please try again, or email '
            'us directly at ' + (getattr(settings, 'CONTACT_EMAIL', '') or 'our address') + '.',
        )

    return render(request, 'contact.html', {'form': form})


def faq_view(request):
    return render(request, 'faq.html')


def size_guide_view(request):
    return render(request, 'size_guide.html')


def shipping_returns_view(request):
    return render(request, 'shipping_returns.html')


def privacy_view(request):
    return render(request, 'privacy.html')


def terms_view(request):
    return render(request, 'terms.html')


# ---------------------------------------------------------------------------
# JSON / AJAX endpoints
# ---------------------------------------------------------------------------
def filter_dresses_api(request):
    """
    Legacy JSON endpoint: returns a flat list of dresses matching the filters.
    Kept for backwards compatibility with earlier scripts.
    """
    dresses = apply_filters(request, base_queryset())

    category_id = request.GET.get('category_id')
    if category_id:
        dresses = dresses.filter(category_id=category_id)
    price = _decimal_or_none(request.GET.get('price'))
    if price is not None:
        dresses = dresses.filter(base_price__lte=price)

    data = [
        {
            'id': dress.id,
            'title': dress.title,
            'slug': dress.slug,
            'category': dress.category.name,
            'price': str(dress.current_price),
            'base_price': str(dress.base_price),
            'on_sale': dress.on_sale,
            'discount_percent': dress.discount_percent,
            'url': dress.get_absolute_url(),
            'image_url': dress.display_image,
        }
        for dress in dresses[:60]
    ]
    return JsonResponse({'count': len(data), 'dresses': data})


def products_api(request):
    """
    Returns the rendered product grid for the current filters so the shop page
    can update without a reload. Also returns pagination markup and a count.
    """
    queryset = apply_filters(request, base_queryset())

    scope = request.GET.get('scope')
    if scope == 'sale':
        queryset = queryset.filter(sale_price__isnull=False)
    elif scope == 'new':
        queryset = queryset.filter(is_new_arrival=True)
    elif scope and scope.startswith('category:'):
        queryset = queryset.filter(category__slug=scope.split(':', 1)[1])

    page_obj = paginate(request, queryset)
    wishlist_ids = wishlist_store.get_wishlist(request.session)

    grid_html = render_to_string(
        'partials/product_grid.html',
        {'dresses': page_obj.object_list, 'wishlist_ids': wishlist_ids},
        request=request,
    )
    pagination_html = render_to_string(
        'partials/pagination.html',
        {'page_obj': page_obj, 'paginator': page_obj.paginator},
        request=request,
    )
    return JsonResponse({
        'html': grid_html,
        'pagination': pagination_html,
        'count': page_obj.paginator.count,
        'page': page_obj.number,
        'num_pages': page_obj.paginator.num_pages,
    })


def quick_view_api(request, slug):
    """Product data for the quick-view modal."""
    dress = get_object_or_404(
        Dress.live.select_related('category', 'vendor').prefetch_related('variants'),
        slug=slug,
    )
    return JsonResponse({
        'id': dress.id,
        'title': dress.title,
        'slug': dress.slug,
        'category': dress.category.name,
        'description': dress.short_description or dress.description[:220],
        'price': str(dress.current_price),
        'base_price': str(dress.base_price),
        'on_sale': dress.on_sale,
        'discount_percent': dress.discount_percent,
        'in_stock': dress.in_stock,
        'rating': dress.average_rating,
        'review_count': dress.review_count,
        'url': dress.get_absolute_url(),
        'images': dress.gallery,
        'sizes': [
            {'code': variant.size, 'label': variant.get_size_display(), 'in_stock': variant.in_stock}
            for variant in dress.sizes
        ],
        'colors': [
            {'name': variant.color_name, 'hex': variant.color_hex}
            for variant in dress.colors
        ],
    })


@require_POST
def newsletter_subscribe_view(request):
    form = NewsletterForm(request.POST)
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest'

    if form.is_valid():
        NewsletterSubscriber.objects.get_or_create(email=form.cleaned_data['email'])
        text = "You're on the list. Watch your inbox for 15% off."
        if is_ajax:
            return JsonResponse({'ok': True, 'message': text})
        messages.success(request, text)
    else:
        email = (request.POST.get('email') or '').strip().lower()
        if email and NewsletterSubscriber.objects.filter(email=email).exists():
            text = "You're already subscribed - thank you!"
            if is_ajax:
                return JsonResponse({'ok': True, 'message': text})
            messages.info(request, text)
        else:
            text = 'Please enter a valid email address.'
            if is_ajax:
                return JsonResponse({'ok': False, 'message': text}, status=400)
            messages.error(request, text)

    return redirect(request.META.get('HTTP_REFERER', 'home'))


# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------
def error_404(request, exception=None):
    return render(request, '404.html', status=404)


def error_500(request):
    return render(request, '500.html', status=500)


# ---------------------------------------------------------------------------
# Backwards compatible aliases
# ---------------------------------------------------------------------------
def catalog_view(request):
    """Older name for the shop listing."""
    return shop_all_view(request)
