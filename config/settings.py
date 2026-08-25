import os
from pathlib import Path

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


def load_env(path):
    """
    Read a simple KEY=value .env file into os.environ.

    Kept dependency-free on purpose. Real environment variables always win, so
    a hosting platform's config overrides the file without any code changes.
    """
    if not path.exists():
        return
    for raw_line in path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, _, value = line.partition('=')
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env(BASE_DIR / '.env')


SECRET_KEY = 'django-insecure-o)7sarqw9h*e5jemmgp%t#qfjk$ltl6_5hu%x@u-i4*i)7&f__'

DEBUG = True

ALLOWED_HOSTS = ['localhost', '127.0.0.1', '[::1]', 'testserver']


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',

    # Tailwind & Live Reload
    'tailwind',
    'theme',
    'django_browser_reload',

    # Project Apps
    'store',
    'cart',
    'accounts',
    'vendors',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',

    # Browser reload middleware
    'django_browser_reload.middleware.BrowserReloadMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',

                # Project context processors
                'store.context_processors.navigation',
                'cart.context_processors.cart',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# Password validation - kept simple: only a minimum length is enforced.
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
]


# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True


# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATICFILES_DIRS = [
    os.path.join(BASE_DIR, 'static'),
]
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

# Uploaded media (product photography)
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# Authentication redirects
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'profile'
LOGOUT_REDIRECT_URL = 'home'


# Sessions (the guest cart and wishlist live here)
SESSION_ENGINE = 'django.contrib.sessions.backends.db'
SESSION_COOKIE_AGE = 60 * 60 * 24 * 14  # two weeks
SESSION_SAVE_EVERY_REQUEST = True

CART_SESSION_ID = 'cart'
WISHLIST_SESSION_ID = 'wishlist'


# Messages -> mapped onto Tailwind friendly tags
from django.contrib.messages import constants as message_constants  # noqa: E402

MESSAGE_TAGS = {
    message_constants.DEBUG: 'debug',
    message_constants.INFO: 'info',
    message_constants.SUCCESS: 'success',
    message_constants.WARNING: 'warning',
    message_constants.ERROR: 'error',
}


# --------------------------------------------------
# EMAIL
# Credentials come from .env (gitignored), never from this file.
# --------------------------------------------------
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'true').lower() == 'true'
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')

# Google shows app passwords in groups of four; the spaces are cosmetic.
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '').replace(' ', '')
EMAIL_TIMEOUT = 20

# Real SMTP once credentials exist, otherwise print to the console so the site
# still works for anyone who clones it without a .env.
EMAIL_BACKEND = os.environ.get(
    'EMAIL_BACKEND',
    'django.core.mail.backends.smtp.EmailBackend'
    if EMAIL_HOST_USER and EMAIL_HOST_PASSWORD
    else 'django.core.mail.backends.console.EmailBackend',
)

# Gmail rewrites the From header to the authenticated account anyway, so keep
# them the same and let Reply-To carry the customer's address.
DEFAULT_FROM_EMAIL = (
    f'Divishaa Couture <{EMAIL_HOST_USER}>' if EMAIL_HOST_USER
    else 'Divishaa Couture <hello@divishaa.test>'
)
SERVER_EMAIL = EMAIL_HOST_USER or DEFAULT_FROM_EMAIL

# Where contact form enquiries land.
CONTACT_EMAIL = os.environ.get('CONTACT_EMAIL') or EMAIL_HOST_USER


# Storefront settings used across templates and checkout
SITE_NAME = 'Divishaa Couture'
SITE_TAGLINE = 'Couture dresses, cut and finished by hand.'
ORDER_PREFIX = 'DVC'

# The logo is drawn inline by templates/partials/logo.html so it inherits the
# page serif and recolours on dark sections. To use your own artwork instead,
# drop the file in static/img/ and point SITE_LOGO at it - the partial falls
# back to an <img> tag whenever this is set.
SITE_LOGO = ''            # e.g. 'img/logo.png'
SITE_LOGO_LIGHT = ''      # optional light-on-dark variant for the footer

FREE_SHIPPING_THRESHOLD = 150
STANDARD_SHIPPING_COST = 12
TAX_RATE = '0.08'


# --------------------------------------------------
# TAILWIND & DEV CONFIGURATION
# --------------------------------------------------
TAILWIND_APP_NAME = 'theme'

INTERNAL_IPS = [
    "127.0.0.1",
]
