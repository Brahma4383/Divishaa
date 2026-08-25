from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def vendor_required(view_func):
    """
    Gate a dashboard view behind an approved shop.

    Anonymous -> login. Signed in without a shop -> the seller signup page.
    Shop awaiting approval or suspended -> the holding page. Otherwise the
    vendor is attached to ``request.vendor`` for the view to use.
    """

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        vendor = getattr(request.user, 'vendor', None)

        if vendor is None:
            messages.info(request, 'Open a shop to reach the vendor dashboard.')
            return redirect('vendor_register')

        if not vendor.is_live:
            return redirect('vendor_pending')

        request.vendor = vendor
        return view_func(request, *args, **kwargs)

    return _wrapped


def vendor_account_required(view_func):
    """
    Like ``vendor_required`` but allows shops that are not approved yet.

    Used by the holding page and shop settings, so a pending seller can still
    finish their profile while they wait.
    """

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        vendor = getattr(request.user, 'vendor', None)
        if vendor is None:
            messages.info(request, 'Open a shop to reach the vendor dashboard.')
            return redirect('vendor_register')

        request.vendor = vendor
        return view_func(request, *args, **kwargs)

    return _wrapped
