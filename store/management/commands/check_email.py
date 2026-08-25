"""
Verify the outgoing mail configuration.

    python manage.py check_email            # authenticate only, sends nothing
    python manage.py check_email --send     # also send a test message to CONTACT_EMAIL
"""

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Check SMTP credentials, and optionally send a test email."

    def add_arguments(self, parser):
        parser.add_argument(
            '--send', action='store_true',
            help='Send a real test message to CONTACT_EMAIL after authenticating.',
        )

    def handle(self, *args, **options):
        recipient = getattr(settings, 'CONTACT_EMAIL', '') or settings.EMAIL_HOST_USER

        self.stdout.write('Configuration')
        self.stdout.write(f"  backend    : {settings.EMAIL_BACKEND}")
        self.stdout.write(f"  host       : {settings.EMAIL_HOST}:{settings.EMAIL_PORT} (TLS {settings.EMAIL_USE_TLS})")
        self.stdout.write(f"  user       : {settings.EMAIL_HOST_USER or '(not set)'}")
        self.stdout.write(
            f"  password   : {'set, ' + str(len(settings.EMAIL_HOST_PASSWORD)) + ' chars' if settings.EMAIL_HOST_PASSWORD else '(not set)'}"
        )
        self.stdout.write(f"  contact to : {recipient or '(not set)'}")
        self.stdout.write('')

        if 'console' in settings.EMAIL_BACKEND:
            self.stdout.write(self.style.WARNING(
                'Console backend is active - mail prints to the terminal instead of sending.\n'
                'Add EMAIL_HOST_USER and EMAIL_HOST_PASSWORD to .env to send for real.'
            ))
            return

        # --- authenticate (no message leaves the building) -----------------
        self.stdout.write('Authenticating with the mail server...')
        connection = get_connection()
        try:
            connection.open()
        except Exception as exc:  # noqa: BLE001 - report any SMTP failure plainly
            self.stdout.write(self.style.ERROR(f'  FAILED: {type(exc).__name__}: {exc}'))
            self.stdout.write('')
            self.stdout.write(
                'If this is a Gmail 535 BadCredentials error, check that:\n'
                '  1. 2-Step Verification is ON for the account.\n'
                '  2. The password came from https://myaccount.google.com/apppasswords\n'
                '     (an App Password, not the normal Gmail password).\n'
                '  3. It is the current one - regenerating invalidates the old password.\n'
                '  4. EMAIL_HOST_USER is the same account the App Password belongs to.'
            )
            return
        finally:
            try:
                connection.close()
            except Exception:  # noqa: BLE001
                pass

        self.stdout.write(self.style.SUCCESS('  OK - the mail server accepted these credentials.'))

        if not options['send']:
            self.stdout.write('')
            self.stdout.write('No message was sent. Re-run with --send to deliver a test email.')
            return

        # --- send a real test message --------------------------------------
        self.stdout.write(f'Sending a test message to {recipient}...')
        site_name = getattr(settings, 'SITE_NAME', 'Storefront')
        message = EmailMultiAlternatives(
            subject=f'[{site_name}] Test email',
            body=(
                f'This is a test from your {site_name} site.\n\n'
                'If you are reading this, the contact form will reach you.\n'
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient],
        )
        message.attach_alternative(
            f'<p>This is a test from your <strong>{site_name}</strong> site.</p>'
            '<p>If you are reading this, the contact form will reach you.</p>',
            'text/html',
        )

        try:
            message.send(fail_silently=False)
        except Exception as exc:  # noqa: BLE001
            self.stdout.write(self.style.ERROR(f'  FAILED: {type(exc).__name__}: {exc}'))
            return

        self.stdout.write(self.style.SUCCESS(f'  Sent. Check the inbox for {recipient}.'))
