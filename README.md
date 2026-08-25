# Divishaa Couture — Fashion Dress Store

A complete Django storefront for the Divishaa Couture dress label: catalogue with live filtering, product
pages with size/colour variants, a session-backed bag, checkout with orders, customer
accounts, reviews and a wishlist.

## Run it

```bash
# from this directory, with the bundled virtualenv
myvenv/Scripts/activate            # Windows
# source myvenv/bin/activate       # macOS / Linux

pip install -r requirements.txt
python manage.py migrate
python manage.py seed_store        # loads 6 collections + 18 dresses + variants
python manage.py createsuperuser   # to reach /admin/
python manage.py tailwind build    # rebuild CSS after editing templates
python manage.py runserver
```

Open http://127.0.0.1:8000/.

While working on templates, run `python manage.py tailwind start` in a second terminal
so the CSS rebuilds on save (django-browser-reload refreshes the page for you).

## Apps

| App        | Responsibility                                                        |
|------------|------------------------------------------------------------------------|
| `store`    | Catalogue, categories, variants, reviews, wishlist, content pages, APIs |
| `cart`     | Session bag, checkout, `Order` / `OrderItem`                            |
| `accounts` | Registration, login, profile + address, order history                   |
| `vendors`  | Shops, the vendor dashboard, public boutique pages                      |
| `theme`    | Tailwind source and the shared `base.html`                              |

## Marketplace: customers and vendors

Two roles, held on `accounts.Profile.role`:

- **Customers** browse and buy. That is the default for every new account.
- **Vendors** additionally get a dashboard and can list products.

A vendor is a `vendors.Vendor` record (one per user) holding the shop name, logo,
banner and contact details. **Products are owned by shops** — `Dress.vendor` — and a
product only reaches a shopper when *all three* of these hold:

```
dress.is_available          # the vendor published it
dress.vendor.is_approved    # staff approved the shop
dress.vendor.is_active      # the shop is not suspended
```

That rule lives in one place, the `Dress.live` manager. **Use `Dress.live` for anything
a customer can reach and `Dress.objects` only in the dashboard and admin** — the storefront,
search, cart and checkout all go through `Dress.live`, so unapproving or suspending a shop
pulls its products everywhere at once, including out of bags that already contain them.

### Signing up as a vendor

`/vendor/register/` is public (it is linked from the footer); the form appears once the
visitor signs in. Submitting it creates the shop with `is_approved = False` and flips the
profile role to `vendor`. Until a staff member approves it in the admin, the seller sees a
holding page and can edit their shop profile but nothing else. Approve shops at
**Admin → Vendors → Vendor**, either with the `is_approved` checkbox or the *Approve
selected shops* action.

### Vendor dashboard

| URL | Name | Page |
|-----|------|------|
| `/vendor/dashboard/` | `vendor_dashboard` | Revenue, units, stock and fulfilment stats |
| `/vendor/products/` | `vendor_products` | Own products, filter by live/draft/sale/out-of-stock |
| `/vendor/products/new/` | `vendor_product_create` | Add a product with its sizes and colours |
| `/vendor/products/<pk>/edit/` | `vendor_product_edit` | Edit, including the variant formset |
| `/vendor/products/<pk>/toggle/` | `vendor_product_toggle` | Publish / unpublish in one click |
| `/vendor/products/<pk>/delete/` | `vendor_product_delete` | Delete (past orders keep their record) |
| `/vendor/orders/` | `vendor_orders` | Orders containing this shop's lines |
| `/vendor/orders/<number>/` | `vendor_order_detail` | Only this shop's lines, with fulfilment status |
| `/vendor/settings/` | `vendor_settings` | Shop name, logo, banner, description, contact |

Public shop pages: `/boutiques/` (directory) and `/boutique/<slug>/` (one shop).

### Isolation

Every dashboard view scopes its lookup to the signed-in shop
(`get_object_or_404(Dress, pk=pk, vendor=request.vendor)`), so one vendor asking for
another's product gets a 404 rather than a permission check that could be forgotten.
Orders work the same way: a vendor sees only their own lines, and their own line totals,
never the other shops' items on the same order.

An order can span several shops, so `OrderItem` carries its own `vendor` and
`fulfilment_status` — vendor A can mark their line shipped while vendor B is still packing.

### Demo shops

`python manage.py seed_store` creates four shops. Sign in as any of them with password
`vendorpass123` to try the dashboard:

| Username | Shop | State |
|----------|------|-------|
| `gulmohar` | Gulmohar Atelier | approved |
| `saltandsilk` | Salt & Silk | approved |
| `divishaa_house` | Divishaa Atelier | approved (in-house label) |
| `newthread` | New Thread Studio | **awaiting approval** — use it to see the holding page |

Add `--reassign` to spread existing products evenly across the approved shops.

## Responsive layout

Mobile-first throughout, verified down to a **320px** viewport (iPhone SE / small Android).
Breakpoints follow Tailwind defaults: `sm` 640, `md` 768, `lg` 1024, `xl` 1280.

Layout shifts by breakpoint:

| Area | Phone | `sm` | `lg` |
|------|-------|------|------|
| Navigation | hamburger drawer | — | full nav bar + mega-dropdown |
| Product grid | 2 columns | 2 | 3, then 4 at `xl` |
| Shop filters | slide-in drawer | — | fixed left rail |
| Product page | stacked | — | gallery / buy box side by side |
| Vendor dashboard | horizontally scrolling tab strip | — | vertical sidebar |
| Vendor product rows | stacked cards with labels | — | 12-column table |
| Wide tables | scroll inside their own container | | |

Rules the layout holds to, and that `scratchpad/responsive.py` re-checks:

- **Nothing scrolls the page sideways.** Any fixed pixel width over 320px must either
  scroll inside its own `overflow-x-auto`, be out of flow (`absolute`/`fixed`), or be
  `hidden` until a breakpoint. `body { overflow-x: clip }` is a safety net — `clip`
  rather than `hidden`, because `hidden` would break every `position: sticky` on the page.
- **Every `<table>` sits in a scroll container**, so the size guide and shipping tables
  swipe sideways rather than stretching the page.
- **Grids showing 3+ columns on a phone are justified** (size buttons, gallery thumbs,
  hero stats — all tiny cells). Anything else must start at 1–2 columns.
- **Touch has no hover.** Product cards show an always-visible add-to-bag button below
  `sm`; the hover row with quick view only appears where hovering exists.
- **Floating UI never covers the buy button.** The product page's sticky add-to-bag bar
  lifts the back-to-top button and the toast stack above it (`.has-sticky-bar`).

Run the audit after changing templates:

```bash
python manage.py tailwind build     # first - the audit reads rendered output
python scratchpad/responsive.py     # 27 pages, ~90 assertions
```

## Email

Credentials live in `.env` (gitignored) and are read by the small loader at the top of
`config/settings.py`. Real environment variables win over the file, so a hosting platform's
config panel overrides it without touching code. Copy `.env.example` to `.env` to start:

```ini
EMAIL_HOST_USER=you@gmail.com
EMAIL_HOST_PASSWORD=xxxx xxxx xxxx xxxx   # Google App Password; spaces are stripped
CONTACT_EMAIL=you@gmail.com               # where enquiries land
```

With both credentials present the SMTP backend is used; without them it falls back to the
console backend, so the site still runs for anyone who clones it without a `.env`.

Check the setup at any time:

```bash
python manage.py check_email          # authenticates only - sends nothing
python manage.py check_email --send   # also sends a test message to CONTACT_EMAIL
```

**Gmail App Password**, not your normal password: turn on 2-Step Verification, then create
one at https://myaccount.google.com/apppasswords. A `535 BadCredentials` error means the
password is wrong, expired, or belongs to a different account than `EMAIL_HOST_USER`.

### Contact form

`/contact/` **emails enquiries straight to `CONTACT_EMAIL` and stores nothing** — there is
no database model behind it. `store/emails.py` builds a plain-text + HTML message with the
customer's address in **Reply-To**, so hitting reply in Gmail answers them directly while
the From header stays the authenticated account (which Gmail requires).

The form carries a hidden honeypot field; a filled one is discarded silently. If SMTP
fails, the page apologises and keeps what the customer typed rather than erroring.

Order confirmations also go out over the same connection once SMTP is configured — they
previously only printed to the console.

## Media and uploads

Everything uploaded is written under `media/` in the project root (`MEDIA_ROOT`) and
served from `/media/`:

```
media/
├── dresses/<shop-slug>/            product photos
│   └── <shop-slug>/variants/       per-colour photos
├── categories/                     collection imagery
├── vendors/<shop-slug>/            shop logos and banners
└── avatars/                        customer profile photos
```

Paths are built by the helpers in `store/uploads.py`. Filing per shop keeps one vendor's
imagery away from another's, and stored filenames are randomised so an uploaded name can
never overwrite or reveal a neighbour's file. Uploads are validated at the model level
(so the admin is covered too): JPG/PNG/WebP/AVIF only, 5 MB maximum.

Products can also use a remote `image_url` instead of an upload — that is what the seed
data uses, so the demo catalogue works without any image files on disk.

In development Django serves `/media/` via the `static()` helper in `config/urls.py`.
**In production, `DEBUG = False` stops that** — point your web server at `MEDIA_ROOT`, or
the uploaded images will 404.

## Routes

**Storefront**

| URL | Name | Page |
|-----|------|------|
| `/` | `home` | Landing page: hero, collections, featured, sale, reviews |
| `/shop/` | `shop_all` | Full catalogue with filters, sort and pagination |
| `/new-arrivals/` | `new_arrivals` | Newest pieces |
| `/sale/` | `sale` | Reduced pieces, with countdown |
| `/categories/` | `categories` | All collections |
| `/category/<slug>/` | `category_detail` | One collection |
| `/apparel/` | `apparel` | Apparel listing (`?type=` tabs still work) |
| `/search/?q=` | `search` | Search results |
| `/dress/<slug>/` | `dress_detail` | Product page |
| `/dress/<slug>/review/` | `add_review` | Post or update a review (POST, login required) |
| `/boutiques/` | `boutiques` | Directory of every approved shop |
| `/boutique/<slug>/` | `boutique` | One vendor's public shop page |
| `/wishlist/` | `wishlist` | Saved pieces |

**Content**

`/about/` `/contact/` `/faq/` `/size-guide/` `/shipping-returns/` `/privacy/` `/terms/`

**Bag & checkout**

| URL | Name |
|-----|------|
| `/cart/` | `cart_detail` |
| `/cart/add/<id>/` | `cart_add` |
| `/cart/update/` `/cart/remove/` `/cart/clear/` | `cart_update` / `cart_remove` / `cart_clear` |
| `/cart/checkout/` | `checkout` |
| `/cart/order/<number>/` | `order_complete` |

**Account**

| URL | Name |
|-----|------|
| `/accounts/login/` `/accounts/register/` `/accounts/logout/` | `login` / `register` / `logout` |
| `/accounts/profile/` `/accounts/profile/edit/` `/accounts/profile/password/` | `profile` / `profile_edit` / `password_change` |
| `/accounts/orders/` `/accounts/orders/<number>/` | `order_history` / `account_order_detail` |

**JSON endpoints** (used by the JavaScript)

| URL | Returns |
|-----|---------|
| `/api/products/` | Rendered product grid + pagination for the current filters |
| `/api/quick-view/<slug>/` | Product data for the quick-view modal |
| `/api/filter/` | Flat JSON product list (legacy) |
| `/cart/data/` | Bag snapshot + drawer markup |
| `/wishlist/toggle/` | Toggle a saved piece |
| `/newsletter/subscribe/` | Newsletter signup |

## JavaScript

| File | What it does |
|------|--------------|
| `static/js/main.js` | Shared helpers (`DIVISHAA.post/get/toast`), header, dropdowns, mobile menu, search overlay, accordions, quick-view modal, countdowns, reveal-on-scroll, newsletter, password strength |
| `static/js/cart.js` | Add / update / remove over AJAX, cart drawer, header badges, wishlist toggle |
| `static/js/shop.js` | Live filtering — updates the URL, swaps the grid, supports back/forward |
| `static/js/product.js` | Gallery + zoom, colour swap, size validation, quantity stepper, star input, sticky buy bar |
| `static/js/checkout.js` | Inline field validation and double-submit guard |

`base.html` publishes every endpoint on `window.DIVISHAA.urls`, so no URL is hardcoded in JS.
Every interactive feature has a server-rendered fallback: filters submit as a normal GET
form, add-to-bag posts a real form, and Django messages render without JavaScript.

## Branding

The logo is drawn as **inline SVG** in `templates/partials/logo.html`, so it inherits the
page serif (Cormorant Garamond) and recolours per section — maroon on cream in the header,
cream on the dark footer, with the sewing machine, flourishes and "COUTURE" always gold.

```django
{% include 'partials/logo.html' %}                       {# compact header lockup #}
{% include 'partials/logo.html' with variant='full' %}   {# framed stacked mark #}
{% include 'partials/logo.html' with tone='light' %}     {# for dark backgrounds #}
```

**To use your own logo file instead**, drop it in `static/img/` and point `SITE_LOGO` at
it — the partial switches to an `<img>` tag with no template changes:

```python
SITE_LOGO = 'img/logo.png'          # used everywhere
SITE_LOGO_LIGHT = 'img/logo-white.png'   # optional, for the dark footer
```

Standalone copies live at `static/img/logo.svg` (full mark) and `static/img/favicon.svg`
(the sewing machine, used as the browser tab icon).

The palette in `theme/static_src/src/styles.css` is taken from the logo: `brand-*` is the
maroon scale (`brand-600` = `#7a1b2e`, the wordmark colour) and `gold-*` is the antique
gold (`gold-500` = `#b8944a`). Gold is reserved for decoration and for dark backgrounds —
its mid tones do not carry enough contrast for small text on cream.

## Store settings

Tune these in `config/settings.py`:

```python
SITE_NAME = 'Divishaa Couture'
SITE_TAGLINE = 'Couture dresses, cut and finished by hand.'
ORDER_PREFIX = 'DVC'            # order numbers look like DVC-4A90976F
FREE_SHIPPING_THRESHOLD = 150   # free shipping over this subtotal
STANDARD_SHIPPING_COST = 12
TAX_RATE = '0.08'
```

## Notes

- Products accept either an uploaded `primary_image` or a remote `image_url`; the seed
  data uses remote images so no files are needed to see the site populated.
- Order confirmation emails print to the console (`EMAIL_BACKEND` in settings). Swap the
  backend for real delivery.
- `SECRET_KEY` and `DEBUG = True` are development values. Set them from the environment
  and add your host to `ALLOWED_HOSTS` before deploying.
