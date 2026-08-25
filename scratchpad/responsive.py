"""
Responsive audit. Renders every page and checks the rules that actually cause
horizontal scroll or unreadable layouts on a 320px phone.
"""
import os
import re
import sys
import django

sys.path.insert(0, r"c:\Users\Admin\Desktop\Car-Game\personal project")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ.setdefault("EMAIL_BACKEND", "django.core.mail.backends.locmem.EmailBackend")
django.setup()

from django.test import Client
from django.test.utils import setup_test_environment

setup_test_environment()

from store.models import Category, Dress
from vendors.models import Vendor

failures = []
warnings = []


def check(label, condition, detail=""):
    print(("OK   " if condition else "FAIL ") + label + ((" -> " + str(detail)) if detail else ""))
    if not condition:
        failures.append(label)


dress = Dress.live.first()
category = Category.objects.first()
vendor = Vendor.objects.filter(is_approved=True).first()

client = Client()
gulmohar = Vendor.objects.get(slug="gulmohar-atelier")
seller = Client()
seller.force_login(gulmohar.user)

PAGES = [
    ("home", client, "/"),
    ("shop", client, "/shop/"),
    ("new arrivals", client, "/new-arrivals/"),
    ("sale", client, "/sale/"),
    ("collections", client, "/categories/"),
    ("category", client, f"/category/{category.slug}/"),
    ("product", client, f"/dress/{dress.slug}/"),
    ("search", client, "/search/?q=silk"),
    ("wishlist", client, "/wishlist/"),
    ("boutiques", client, "/boutiques/"),
    ("boutique", client, f"/boutique/{vendor.slug}/"),
    ("cart", client, "/cart/"),
    ("about", client, "/about/"),
    ("contact", client, "/contact/"),
    ("faq", client, "/faq/"),
    ("size guide", client, "/size-guide/"),
    ("shipping", client, "/shipping-returns/"),
    ("privacy", client, "/privacy/"),
    ("terms", client, "/terms/"),
    ("login", client, "/accounts/login/"),
    ("register", client, "/accounts/register/"),
    ("sell with us", client, "/vendor/register/"),
    ("vendor dashboard", seller, "/vendor/dashboard/"),
    ("vendor products", seller, "/vendor/products/"),
    ("vendor product form", seller, "/vendor/products/new/"),
    ("vendor orders", seller, "/vendor/orders/"),
    ("vendor settings", seller, "/vendor/settings/"),
]

print("=== every page renders ===")
rendered = {}
for name, c, url in PAGES:
    response = c.get(url)
    ok = response.status_code == 200
    check(f"{name:20} {url}", ok, response.status_code)
    if ok:
        rendered[name] = response.content.decode()

print("\n=== no template syntax leaks into the page ===")
# Django's {# ... #} comments are single-line only; a multi-line one renders as
# literal text (and once broke the header layout). Catch any leakage.
LEAKS = ("{#", "#}", "{%", "%}", "{{", "}}")
for name, html in rendered.items():
    found = [token for token in LEAKS if token in html]
    check(f"{name:20} clean of template syntax", not found, found)

print("\n=== viewport meta on every page ===")
missing = [n for n, h in rendered.items()
           if 'name="viewport" content="width=device-width' not in h]
check("all pages declare a device-width viewport", not missing, missing)

def enclosing_class(html, index):
    """The class="..." attribute of the element containing position `index`."""
    start = html.rfind('class="', 0, index)
    if start == -1:
        return ""
    end = html.find('"', start + 7)
    return html[start + 7:end] if end != -1 else ""


print("\n=== no fixed pixel width can widen a phone viewport ===")
# A width over 320px is only safe if it scrolls, is taken out of flow, or is
# display:none until a breakpoint.
WIDE = re.compile(r'(?:min-)?w-\[(\d{3,})px\]')
for name, html in rendered.items():
    offenders = []
    for match in WIDE.finditer(html):
        if int(match.group(1)) <= 320:
            continue
        own = enclosing_class(html, match.start())
        ancestors = html[max(0, match.start() - 1200):match.start()]
        safe = (
            "absolute" in own or "fixed" in own      # out of normal flow
            or "hidden" in own                       # not rendered until a breakpoint
            or "overflow-x-auto" in ancestors        # scrolls inside its container
        )
        if not safe:
            offenders.append(match.group(0) + "  in: " + own[:70])
    check(f"{name:20} wide elements contained", not offenders, offenders)

print("\n=== every <table> can scroll sideways ===")
for name, html in rendered.items():
    bad = []
    for match in re.finditer(r"<table", html):
        window = html[max(0, match.start() - 400):match.start()]
        if "overflow-x-auto" not in window:
            bad.append(match.start())
    check(f"{name:20} tables wrapped", not bad, bad)

print("\n=== grids that render 3+ columns on a phone are justified ===")
# Each of these renders at 320px on purpose because its cells are tiny. Anything
# NOT on this list that shows 3+ columns on a phone is a real bug.
JUSTIFIED = {
    "grid grid-cols-5 gap-2": "size buttons XS-XL, 5x40px inside a max-w-xs drawer",
    "mt-4 grid grid-cols-5 gap-3": "gallery thumbnails, 5x48px",
    "grid grid-cols-5 gap-2 sm:grid-cols-4": "size picker",
    "mt-14 grid max-w-md grid-cols-3 gap-6 border-t border-white/15 pt-8": "hero stats, 3 short numbers",
    "mt-6 grid gap-4 sm:grid-cols-4": "order steps, 1 column on mobile",
}
BARE = re.compile(r'(?<![:\w-])grid-cols-([3-9]|1[0-2])(?![\d])')
for name, html in rendered.items():
    hits = []
    for match in BARE.finditer(html):
        own = enclosing_class(html, match.start())
        # `hidden ... lg:grid` means the grid does not exist on a phone at all.
        if "hidden" in own:
            continue
        if own.strip() in JUSTIFIED:
            continue
        hits.append(own[:80])
    check(f"{name:20} phone grids justified", not hits, hits)

print("\n=== header fits a 320px phone ===")
home = rendered["home"]
check("three-zone grid, not justify-between", "grid-cols-[1fr_auto_1fr]" in home)
check("desktop re-zones for a centred nav", "lg:grid-cols-[auto_1fr_auto]" in home)
check("narrow phones get the compact lockup", 'viewBox="0 0 162 44"' in home)
check("sm and up get the full lockup", 'viewBox="0 0 232 52"' in home)
check("announcement clears its dismiss button", "pr-10" in home)
check("desktop mega-dropdown is lg-only", 'w-[520px]' in home and "lg:flex" in home)

# Widest phone header: 320 - 24 (px-3) = 296 usable. Zones are [1fr auto 1fr],
# so the logo takes its natural width and the sides split what is left.
LOGO_W = 8 * (162 / 44)          # h-8 at the compact aspect ratio
side = (296 - LOGO_W) / 2
icons_w = 2 * 40 + 2             # search + bag at 40px, gap-0.5
check("icon zone fits beside the centred logo at 320px", icons_w <= side,
      f"icons {icons_w:.0f}px vs {side:.0f}px available")
check("menu button fits the other side", 40 <= side, f"40px vs {side:.0f}px")

print("\n=== header states ===")
home_header = home[home.find('id="site-header"'):home.find("</header>")]
check("Home is the first nav item, before New In",
      0 < home_header.find(">Home</a>") < home_header.find(">New In</a>"))
for page, label in [("new arrivals", "New In"), ("collections", "Collections"),
                    ("sale", "Sale"), ("about", "About"), ("boutiques", "Boutiques")]:
    header = rendered[page][rendered[page].find('id="site-header"'):rendered[page].find("</header>")]
    check(f"{label:12} marked current", header.count('aria-current="page"') == 1,
          header.count('aria-current="page"'))
check("home page marks Home current", home_header.count('aria-current="page"') == 1
      and 'aria-current="page">Home</a>' in home_header)
check("icon touch targets are 40px", home.count("h-10 w-10 items-center justify-center rounded-full") >= 3)
check("menu button announces its target", 'aria-controls="mobile-menu"' in home and 'id="mobile-menu"' in home)

print("\n=== product cards on a 2-up mobile grid ===")
shop = rendered["shop"]
check("card meta truncates", 'class="truncate text-[10px]' in shop)
check("touch add-to-bag button present", 'bottom-3 right-3 flex h-9 w-9' in shop)
check("hover row hidden below sm", 'bottom-3 hidden translate-y-3' in shop)

print("\n=== floating UI does not cover the sticky buy bar ===")
product = rendered["product"]
check("sticky buy bar is mobile-only", "data-sticky-buy" in product and "lg:hidden" in product)
css = open(r"c:\Users\Admin\Desktop\Car-Game\personal project\static\css\style.css", encoding="utf-8").read()
check("back-to-top lifts above the bar", "body.has-sticky-bar [data-back-to-top]" in css)
check("toasts lift above the bar", "body.has-sticky-bar [data-toast-stack]" in css)
js = open(r"c:\Users\Admin\Desktop\Car-Game\personal project\static\js\product.js", encoding="utf-8").read()
check("product.js toggles the body class", "has-sticky-bar" in js)

print("\n=== page cannot scroll sideways ===")
check("overflow-x guard uses clip (keeps sticky working)",
      "overflow-x: clip" in css and "overflow-x: hidden" not in css)

print("\n=== mobile navigation exists and is reachable ===")
check("hamburger present", "data-open-menu" in home)
check("mobile drawer present", "data-menu-overlay" in home)
check("desktop nav hidden below lg", 'class="hidden items-center gap-7' in home and 'lg:flex' in home)
check("filter rail is a drawer on mobile", "data-open-filters" in shop and "data-filter-rail" in shop)
vendor_nav = rendered["vendor dashboard"]
check("vendor sidebar scrolls horizontally on mobile",
      "overflow-x-auto" in vendor_nav and "lg:flex-col" in vendor_nav)
check("vendor shop name truncates instead of overflowing",
      "truncate font-display text-2xl leading-tight sm:text-3xl" in vendor_nav)

print("\n=================================================")
if warnings:
    print("WARNINGS:")
    for w in warnings:
        print("  ~", w)
    print()
if failures:
    print(f"{len(failures)} FAILURES:")
    for f in failures:
        print("  -", f)
    sys.exit(1)
print("Responsive audit passed.")
