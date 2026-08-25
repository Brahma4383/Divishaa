from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    # Live Browser Reload endpoint
    path('__reload__/', include('django_browser_reload.urls')),

    path('admin/', admin.site.urls),

    path('cart/', include('cart.urls')),
    path('accounts/', include('accounts.urls')),
    path('vendor/', include('vendors.urls')),

    # The storefront owns the root namespace, so it is included last.
    path('', include('store.urls')),
]

# Error handlers (only used when DEBUG = False)
handler404 = 'store.views.error_404'
handler500 = 'store.views.error_500'

if settings.DEBUG:
    # staticfiles is served by the dev server automatically; media is not.
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
