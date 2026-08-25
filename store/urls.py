from django.urls import path
from django.views.generic import RedirectView

from vendors import views as vendor_views

from . import views

urlpatterns = [
    # --- Storefront ----------------------------------------------------
    path('', views.home_view, name='home'),
    path('shop/', views.shop_all_view, name='shop_all'),
    path('new-arrivals/', views.new_arrivals_view, name='new_arrivals'),
    path('sale/', views.sale_view, name='sale'),
    path('categories/', views.categories_view, name='categories'),
    path('category/<slug:slug>/', views.category_detail_view, name='category_detail'),
    path('apparel/', views.apparel_view, name='apparel'),
    path('search/', views.search_view, name='search'),
    path('dress/<slug:slug>/', views.dress_detail_view, name='dress_detail'),
    path('dress/<slug:slug>/review/', views.add_review_view, name='add_review'),

    # --- Public vendor shops -------------------------------------------
    path('boutiques/', vendor_views.boutique_directory_view, name='boutiques'),
    path('boutique/<slug:slug>/', vendor_views.boutique_view, name='boutique'),

    # --- Wishlist ------------------------------------------------------
    path('wishlist/', views.wishlist_view, name='wishlist'),
    path('wishlist/toggle/', views.wishlist_toggle_view, name='wishlist_toggle'),
    path('wishlist/clear/', views.wishlist_clear_view, name='wishlist_clear'),

    # --- Content pages -------------------------------------------------
    path('about/', views.about_view, name='about'),
    path('contact/', views.contact_view, name='contact'),
    path('faq/', views.faq_view, name='faq'),
    path('size-guide/', views.size_guide_view, name='size_guide'),
    path('shipping-returns/', views.shipping_returns_view, name='shipping_returns'),
    path('privacy/', views.privacy_view, name='privacy'),
    path('terms/', views.terms_view, name='terms'),

    # --- JSON endpoints ------------------------------------------------
    path('api/filter/', views.filter_dresses_api, name='filter_dresses_api'),
    path('api/products/', views.products_api, name='products_api'),
    path('api/quick-view/<slug:slug>/', views.quick_view_api, name='quick_view_api'),
    path('newsletter/subscribe/', views.newsletter_subscribe_view, name='newsletter_subscribe'),

    # --- Legacy URLs kept alive ----------------------------------------
    path('shop_all/', RedirectView.as_view(pattern_name='shop_all', permanent=False)),
    path('new_arrivals/', RedirectView.as_view(pattern_name='new_arrivals', permanent=False)),
]
