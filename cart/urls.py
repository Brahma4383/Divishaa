from django.urls import path

from . import views

urlpatterns = [
    path('', views.cart_detail_view, name='cart_detail'),
    path('add/<int:dress_id>/', views.cart_add_view, name='cart_add'),
    path('update/', views.cart_update_view, name='cart_update'),
    path('remove/', views.cart_remove_view, name='cart_remove'),
    path('clear/', views.cart_clear_view, name='cart_clear'),
    path('data/', views.cart_data_view, name='cart_data'),

    path('checkout/', views.checkout_view, name='checkout'),
    path('order/<str:number>/', views.order_complete_view, name='order_complete'),
]
