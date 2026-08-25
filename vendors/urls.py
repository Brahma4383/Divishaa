from django.urls import path

from . import views

urlpatterns = [
    # --- Becoming a vendor ---------------------------------------------
    path('register/', views.vendor_register_view, name='vendor_register'),
    path('pending/', views.vendor_pending_view, name='vendor_pending'),

    # --- Dashboard ------------------------------------------------------
    path('dashboard/', views.dashboard_view, name='vendor_dashboard'),

    path('products/', views.product_list_view, name='vendor_products'),
    path('products/new/', views.product_create_view, name='vendor_product_create'),
    path('products/<int:pk>/edit/', views.product_edit_view, name='vendor_product_edit'),
    path('products/<int:pk>/delete/', views.product_delete_view, name='vendor_product_delete'),
    path('products/<int:pk>/toggle/', views.product_toggle_view, name='vendor_product_toggle'),

    path('orders/', views.order_list_view, name='vendor_orders'),
    path('orders/<str:number>/', views.order_detail_view, name='vendor_order_detail'),
    path('orders/item/<int:item_id>/status/', views.order_item_status_view, name='vendor_order_item_status'),

    path('settings/', views.shop_settings_view, name='vendor_settings'),
]
