import secrets
from datetime import datetime, timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from cart.models import Order

from .forms import (
    ForgotPasswordForm, ProfileForm, RegisterForm, ResetPasswordForm,
    StoreLoginForm, UserDetailsForm,
)

RESET_SESSION_KEY = 'password_reset'
OTP_VALID_MINUTES = 10


def _safe_next(request, fallback='home'):
    """Only follow ?next= when it points back at this site."""
    destination = request.POST.get('next') or request.GET.get('next')
    if destination and destination.startswith('/') and not destination.startswith('//'):
        return destination
    return reverse(fallback)


def login_view(request):
    if request.user.is_authenticated:
        return redirect('profile')

    form = StoreLoginForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        messages.success(request, f'Welcome back, {form.get_user().first_name or form.get_user().username}!')
        return redirect(_safe_next(request, 'profile'))

    if request.method == 'POST':
        messages.error(request, 'Those details did not match an account.')

    return render(request, 'accounts/login.html', {'form': form})


def register_view(request):
    if request.user.is_authenticated:
        return redirect('profile')

    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Account created. Welcome to the house.')
        return redirect(_safe_next(request, 'profile'))

    return render(request, 'accounts/register.html', {'form': form})


def forgot_password_view(request):
    if request.user.is_authenticated:
        return redirect('profile')

    form = ForgotPasswordForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = User.objects.filter(email__iexact=form.cleaned_data['email']).first()
        otp = f'{secrets.randbelow(1_000_000):06d}'
        request.session[RESET_SESSION_KEY] = {
            'user_id': user.pk,
            'otp': otp,
            'expires': (timezone.now() + timedelta(minutes=OTP_VALID_MINUTES)).isoformat(),
        }
        send_mail(
            f'{settings.SITE_NAME} password reset code',
            (
                f'Hi {user.first_name or user.username},\n\n'
                f'Your one-time password (OTP) is: {otp}\n\n'
                f'It expires in {OTP_VALID_MINUTES} minutes. '
                'If you did not request this, you can ignore this email.\n'
            ),
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
        )
        messages.success(request, f'We emailed a 6-digit OTP to {user.email}.')
        return redirect('reset_password')

    return render(request, 'accounts/forgot_password.html', {'form': form})


def reset_password_view(request):
    if request.user.is_authenticated:
        return redirect('profile')

    data = request.session.get(RESET_SESSION_KEY)
    if not data:
        messages.info(request, 'Request an OTP first.')
        return redirect('forgot_password')

    form = ResetPasswordForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        if timezone.now() > datetime.fromisoformat(data['expires']):
            del request.session[RESET_SESSION_KEY]
            messages.error(request, 'That OTP has expired. Please request a new one.')
            return redirect('forgot_password')

        if form.cleaned_data['otp'] != data['otp']:
            form.add_error('otp', 'Incorrect OTP. Check the code in your email.')
        else:
            user = get_object_or_404(User, pk=data['user_id'])
            user.set_password(form.cleaned_data['new_password1'])
            user.save()
            del request.session[RESET_SESSION_KEY]
            messages.success(request, 'Password reset. You can sign in with your new password.')
            return redirect('login')

    return render(request, 'accounts/reset_password.html', {'form': form})


@require_http_methods(['GET', 'POST'])
def logout_view(request):
    if request.user.is_authenticated:
        logout(request)
        messages.info(request, 'You have been signed out.')
    return redirect('home')


@login_required
def profile_view(request):
    orders = Order.objects.filter(user=request.user).prefetch_related('items')[:5]
    return render(request, 'accounts/profile.html', {
        'profile': request.user.profile,
        'recent_orders': orders,
        'order_count': Order.objects.filter(user=request.user).count(),
    })


@login_required
def profile_edit_view(request):
    user_form = UserDetailsForm(request.POST or None, instance=request.user)
    profile_form = ProfileForm(
        request.POST or None, request.FILES or None, instance=request.user.profile,
    )

    if request.method == 'POST' and user_form.is_valid() and profile_form.is_valid():
        user_form.save()
        profile_form.save()
        messages.success(request, 'Your details have been updated.')
        return redirect('profile')

    return render(request, 'accounts/profile_edit.html', {
        'user_form': user_form,
        'profile_form': profile_form,
    })


@login_required
def order_history_view(request):
    orders = Order.objects.filter(user=request.user).prefetch_related('items')
    return render(request, 'accounts/orders.html', {'orders': orders})


@login_required
def order_detail_view(request, number):
    order = get_object_or_404(
        Order.objects.prefetch_related('items'), number=number, user=request.user,
    )
    return render(request, 'accounts/order_detail.html', {'order': order})


@login_required
def password_change_view(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    for field in form.fields.values():
        field.widget.attrs.update({
            'class': (
                "w-full rounded-lg border border-stone-300 bg-white px-4 py-3 text-sm "
                "text-stone-800 transition focus:border-rose-500 focus:outline-none "
                "focus:ring-2 focus:ring-rose-500/30"
            ),
            'placeholder': '••••••••',
        })

    if request.method == 'POST' and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        messages.success(request, 'Password updated.')
        return redirect('profile')

    return render(request, 'accounts/password_change.html', {'form': form})
