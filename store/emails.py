"""Outbound mail for the storefront."""

import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


def send_order_invoice(order):
    """
    Email the customer their bill once an order is confirmed.

    Sent to the address given at checkout. Uses the same text + HTML pair as
    the rest of the outbound mail; delivery goes over whichever EMAIL_BACKEND
    is configured (console in dev, SMTP once credentials exist).

    Returns True when the message was accepted by the mail server.
    """
    site_name = getattr(settings, 'SITE_NAME', 'Storefront')
    context = {
        'site_name': site_name,
        'order': order,
        'items': order.items.all(),
    }

    message = EmailMultiAlternatives(
        subject=f"[{site_name}] Order {order.number} confirmed - your bill",
        body=render_to_string('emails/order_invoice.txt', context),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[order.email],
    )
    message.attach_alternative(render_to_string('emails/order_invoice.html', context), 'text/html')

    try:
        message.send(fail_silently=False)
    except Exception:
        # The order is already saved - a mail hiccup must never break checkout.
        logger.exception('Order %s: could not send the bill to %s', order.number, order.email)
        return False

    return True


def send_contact_enquiry(data, request=None):
    """
    Email a contact form enquiry to the shop owner.

    Nothing is written to the database - the message only exists as mail. The
    customer's address goes in Reply-To, so hitting reply in Gmail answers them
    directly while the From header stays the authenticated account (which is
    what Gmail requires).

    Returns True when the message was accepted by the mail server.
    """
    recipient = getattr(settings, 'CONTACT_EMAIL', '') or getattr(settings, 'EMAIL_HOST_USER', '')
    if not recipient:
        logger.error('Contact form: no CONTACT_EMAIL or EMAIL_HOST_USER configured.')
        return False

    site_name = getattr(settings, 'SITE_NAME', 'Storefront')
    context = {
        'site_name': site_name,
        'name': data['name'],
        'email': data['email'],
        'subject': data['subject'],
        'message': data['message'],
        'submitted_from': request.build_absolute_uri() if request else '',
    }

    message = EmailMultiAlternatives(
        subject=f"[{site_name}] {data['subject']}",
        body=render_to_string('emails/contact_enquiry.txt', context),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[recipient],
        reply_to=[data['email']],
    )
    message.attach_alternative(render_to_string('emails/contact_enquiry.html', context), 'text/html')

    try:
        message.send(fail_silently=False)
    except Exception:
        # SMTP is out of our control - log it and let the view apologise.
        logger.exception('Contact form: could not send enquiry from %s', data['email'])
        return False

    return True
