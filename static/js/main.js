/* =============================================================================
   Divishaa Couture - main.js
   Shared UI shell: navigation, overlays, toasts, accordions, countdowns and the
   small helpers every other script builds on.
   ========================================================================== */
(function () {
    'use strict';

    var DIVISHAA = window.DIVISHAA = window.DIVISHAA || {};
    DIVISHAA.urls = DIVISHAA.urls || {};

    /* ---------------------------------------------------------------- utils */
    var $ = function (selector, scope) { return (scope || document).querySelector(selector); };
    var $$ = function (selector, scope) {
        return Array.prototype.slice.call((scope || document).querySelectorAll(selector));
    };

    DIVISHAA.$ = $;
    DIVISHAA.$$ = $$;

    /** Read the CSRF token from the cookie, falling back to the inline value. */
    DIVISHAA.getCsrfToken = function () {
        var match = document.cookie.match(/(^|;)\s*csrftoken=([^;]+)/);
        return match ? decodeURIComponent(match[2]) : (DIVISHAA.csrfToken || '');
    };

    /** POST form data to Django and return the parsed JSON. */
    DIVISHAA.post = function (url, data) {
        var body = new FormData();
        Object.keys(data || {}).forEach(function (key) {
            if (data[key] !== undefined && data[key] !== null) { body.append(key, data[key]); }
        });
        return fetch(url, {
            method: 'POST',
            body: body,
            credentials: 'same-origin',
            headers: {
                'X-CSRFToken': DIVISHAA.getCsrfToken(),
                'X-Requested-With': 'XMLHttpRequest'
            }
        }).then(function (response) {
            return response.json().then(function (payload) {
                if (!response.ok) { throw payload; }
                return payload;
            });
        });
    };

    DIVISHAA.get = function (url) {
        return fetch(url, {
            credentials: 'same-origin',
            headers: { 'X-Requested-With': 'XMLHttpRequest' }
        }).then(function (response) {
            if (!response.ok) { throw new Error('Request failed: ' + response.status); }
            return response.json();
        });
    };

    DIVISHAA.formatMoney = function (value) {
        var amount = parseFloat(value || 0);
        return amount.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    };

    /* ---------------------------------------------------------------- toasts */
    var TOAST_STYLES = {
        success: { bar: 'bg-emerald-500', icon: 'M5 13l4 4L19 7' },
        error: { bar: 'bg-brand-500', icon: 'M6 18L18 6M6 6l12 12' },
        warning: { bar: 'bg-amber-500', icon: 'M12 9v4m0 4h.01M10.3 4l-7 12a2 2 0 001.7 3h14a2 2 0 001.7-3l-7-12a2 2 0 00-3.4 0z' },
        info: { bar: 'bg-ink', icon: 'M12 8h.01M11 12h1v4h1' }
    };

    DIVISHAA.toast = function (message, level) {
        var stack = $('[data-toast-stack]');
        if (!stack || !message) { return; }

        var style = TOAST_STYLES[level] || TOAST_STYLES.info;
        var toast = document.createElement('div');
        toast.className =
            'pointer-events-auto flex translate-y-3 items-start gap-3 rounded-xl border border-stone-200 ' +
            'bg-white p-4 opacity-0 shadow-xl shadow-ink/10 transition-all duration-300';
        toast.setAttribute('role', 'status');
        toast.innerHTML =
            '<span class="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full ' + style.bar + ' text-white">' +
                '<svg class="h-3.5 w-3.5" fill="none" stroke="currentColor" stroke-width="2.4" viewBox="0 0 24 24">' +
                    '<path stroke-linecap="round" stroke-linejoin="round" d="' + style.icon + '"/>' +
                '</svg>' +
            '</span>' +
            '<p class="flex-1 text-sm leading-snug text-ink"></p>' +
            '<button type="button" class="shrink-0 p-0.5 text-stone-400 transition hover:text-ink" aria-label="Dismiss">' +
                '<svg class="h-4 w-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">' +
                    '<path stroke-linecap="round" d="M6 18L18 6M6 6l12 12"/></svg>' +
            '</button>';

        toast.querySelector('p').textContent = message;
        stack.appendChild(toast);

        requestAnimationFrame(function () {
            toast.classList.remove('translate-y-3', 'opacity-0');
        });

        var dismiss = function () {
            toast.classList.add('translate-y-3', 'opacity-0');
            setTimeout(function () { toast.remove(); }, 300);
        };
        toast.querySelector('button').addEventListener('click', dismiss);
        setTimeout(dismiss, 4200);
    };

    /** Promote server-rendered Django messages into toasts on first paint. */
    function flushServerMessages() {
        var holder = $('[data-server-messages]');
        if (!holder) { return; }
        $$('span[data-level]', holder).forEach(function (node, index) {
            setTimeout(function () {
                DIVISHAA.toast(node.textContent.trim(), node.getAttribute('data-level'));
            }, index * 160);
        });
        holder.remove();
    }

    /* ------------------------------------------------------- overlay helper */
    /**
     * Generic slide-in overlay controller shared by the menu, cart and filters.
     * `panelTransform` is the closed-state translate class.
     */
    function createOverlay(options) {
        var overlay = $(options.overlay);
        if (!overlay) { return null; }

        var panel = options.panel ? $(options.panel, overlay) : null;
        var backdrop = options.backdrop ? $(options.backdrop, overlay) : null;
        var isOpen = false;

        function open() {
            if (isOpen) { return; }
            isOpen = true;
            overlay.classList.remove('pointer-events-none');
            if (backdrop) { backdrop.classList.remove('opacity-0'); }
            if (panel) { panel.classList.remove(options.closedClass); }
            if (overlay.hasAttribute('data-search-overlay') || overlay.hasAttribute('data-quickview-overlay')) {
                overlay.classList.remove('opacity-0');
            }
            document.body.style.overflow = 'hidden';
            if (typeof options.onOpen === 'function') { options.onOpen(); }
        }

        function close() {
            if (!isOpen) { return; }
            isOpen = false;
            if (backdrop) { backdrop.classList.add('opacity-0'); }
            if (panel) { panel.classList.add(options.closedClass); }
            if (overlay.hasAttribute('data-search-overlay') || overlay.hasAttribute('data-quickview-overlay')) {
                overlay.classList.add('opacity-0');
            }
            document.body.style.overflow = '';
            setTimeout(function () {
                if (!isOpen) { overlay.classList.add('pointer-events-none'); }
            }, 300);
            if (typeof options.onClose === 'function') { options.onClose(); }
        }

        $$(options.openTrigger).forEach(function (trigger) {
            trigger.addEventListener('click', function (event) {
                event.preventDefault();
                open();
            });
        });

        document.addEventListener('click', function (event) {
            var closer = event.target.closest(options.closeTrigger);
            if (closer && overlay.contains(closer)) {
                // Links inside a panel (e.g. "Start shopping") must still navigate.
                if (closer.tagName !== 'A') { event.preventDefault(); }
                close();
            }
        });

        return { open: open, close: close, isOpen: function () { return isOpen; } };
    }

    DIVISHAA.createOverlay = createOverlay;

    /* -------------------------------------------------------------- header */
    function initHeader() {
        var header = $('#site-header');
        if (!header) { return; }

        var lastScroll = 0;
        window.addEventListener('scroll', function () {
            var current = window.scrollY;
            header.classList.toggle('shadow-lg', current > 12);
            header.classList.toggle('shadow-ink/5', current > 12);
            lastScroll = current;
        }, { passive: true });
    }

    function initAnnouncement() {
        var bar = $('#announcement-bar');
        var button = $('[data-dismiss-announcement]');
        if (!bar || !button) { return; }

        if (sessionStorage.getItem('divishaa:announcement') === 'dismissed') {
            bar.remove();
            return;
        }
        button.addEventListener('click', function () {
            bar.style.height = bar.offsetHeight + 'px';
            requestAnimationFrame(function () {
                bar.style.transition = 'height 260ms ease, opacity 200ms ease';
                bar.style.overflow = 'hidden';
                bar.style.height = '0px';
                bar.style.opacity = '0';
            });
            setTimeout(function () { bar.remove(); }, 300);
            sessionStorage.setItem('divishaa:announcement', 'dismissed');
        });
    }

    /* ----------------------------------------------------------- dropdowns */
    function initDropdowns() {
        var dropdowns = $$('[data-dropdown]');

        dropdowns.forEach(function (dropdown) {
            var toggle = $('[data-dropdown-toggle]', dropdown);
            if (!toggle) { return; }

            var closeTimer = null;

            function setOpen(state) {
                dropdown.setAttribute('data-open', state ? 'true' : 'false');
                toggle.setAttribute('aria-expanded', state ? 'true' : 'false');
            }

            toggle.addEventListener('click', function (event) {
                event.stopPropagation();
                var willOpen = dropdown.getAttribute('data-open') !== 'true';
                dropdowns.forEach(function (other) { other.setAttribute('data-open', 'false'); });
                setOpen(willOpen);
            });

            // Hover on pointer devices, click everywhere else.
            dropdown.addEventListener('mouseenter', function () {
                if (!window.matchMedia('(hover: hover)').matches) { return; }
                clearTimeout(closeTimer);
                setOpen(true);
            });
            dropdown.addEventListener('mouseleave', function () {
                if (!window.matchMedia('(hover: hover)').matches) { return; }
                closeTimer = setTimeout(function () { setOpen(false); }, 180);
            });
        });

        document.addEventListener('click', function () {
            dropdowns.forEach(function (dropdown) { dropdown.setAttribute('data-open', 'false'); });
        });
    }

    /* ---------------------------------------------------------- accordions */
    function initAccordions() {
        $$('[data-accordion]').forEach(function (accordion) {
            var toggle = $('[data-accordion-toggle]', accordion);
            var panel = $('[data-accordion-panel]', accordion);
            if (!toggle || !panel) { return; }

            toggle.setAttribute('aria-expanded', 'false');
            toggle.addEventListener('click', function () {
                var open = panel.classList.contains('grid-rows-[1fr]');
                panel.classList.toggle('grid-rows-[1fr]', !open);
                panel.classList.toggle('grid-rows-[0fr]', open);
                toggle.setAttribute('aria-expanded', String(!open));
                var chevron = toggle.querySelector('svg');
                if (chevron) { chevron.classList.toggle('rotate-180', !open); }
            });
        });
    }

    /* ------------------------------------------------------------ reveals */
    function initReveals() {
        var targets = $$('[data-reveal]');
        if (!targets.length) { return; }

        if (!('IntersectionObserver' in window)) {
            targets.forEach(function (node) { node.classList.add('is-revealed'); });
            return;
        }

        targets.forEach(function (node) { node.classList.add('reveal'); });

        var observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.classList.add('is-revealed');
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });

        targets.forEach(function (node) { observer.observe(node); });
    }

    /* --------------------------------------------------------- back to top */
    function initBackToTop() {
        var button = $('[data-back-to-top]');
        if (!button) { return; }

        window.addEventListener('scroll', function () {
            var visible = window.scrollY > 600;
            button.classList.toggle('opacity-0', !visible);
            button.classList.toggle('translate-y-3', !visible);
            button.classList.toggle('pointer-events-none', !visible);
        }, { passive: true });

        button.addEventListener('click', function () {
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });
    }

    /* ---------------------------------------------------------- countdowns */
    function initCountdowns() {
        var blocks = $$('[data-countdown]');
        if (!blocks.length) { return; }

        blocks.forEach(function (block) {
            var hours = parseInt(block.getAttribute('data-hours'), 10) || 12;
            var storageKey = 'divishaa:countdown:' + hours;
            var deadline = parseInt(sessionStorage.getItem(storageKey), 10);

            if (!deadline || deadline < Date.now()) {
                deadline = Date.now() + hours * 3600 * 1000;
                sessionStorage.setItem(storageKey, String(deadline));
            }

            var hoursEl = $('[data-countdown-hours]', block);
            var minutesEl = $('[data-countdown-minutes]', block);
            var secondsEl = $('[data-countdown-seconds]', block);

            function pad(value) { return String(value).padStart(2, '0'); }

            function tick() {
                var remaining = Math.max(0, deadline - Date.now());
                var totalSeconds = Math.floor(remaining / 1000);
                if (hoursEl) { hoursEl.textContent = pad(Math.floor(totalSeconds / 3600)); }
                if (minutesEl) { minutesEl.textContent = pad(Math.floor((totalSeconds % 3600) / 60)); }
                if (secondsEl) { secondsEl.textContent = pad(totalSeconds % 60); }
            }

            tick();
            setInterval(tick, 1000);
        });
    }

    /* ------------------------------------------------------------ search */
    function initSearch() {
        var overlay = createOverlay({
            overlay: '[data-search-overlay]',
            openTrigger: '[data-open-search]',
            closeTrigger: '[data-close-search]',
            closedClass: 'hidden',
            onOpen: function () {
                var input = $('[data-search-input]');
                if (input) { setTimeout(function () { input.focus(); }, 120); }
            }
        });
        if (!overlay) { return; }

        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape') { overlay.close(); }
            // "/" opens search unless the shopper is already typing somewhere.
            if (event.key === '/' && !/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) {
                event.preventDefault();
                overlay.open();
            }
        });

        DIVISHAA.searchOverlay = overlay;
    }

    /* -------------------------------------------------------- mobile menu */
    function initMobileMenu() {
        var menu = createOverlay({
            overlay: '[data-menu-overlay]',
            panel: '[data-menu-panel]',
            backdrop: '[data-menu-backdrop]',
            openTrigger: '[data-open-menu]',
            closeTrigger: '[data-close-menu]',
            closedClass: '-translate-x-full'
        });
        if (!menu) { return; }

        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape') { menu.close(); }
        });
        DIVISHAA.mobileMenu = menu;
    }

    /* ---------------------------------------------------------- quick view */
    function initQuickView() {
        var overlay = createOverlay({
            overlay: '[data-quickview-overlay]',
            openTrigger: '[data-never-matches-quickview]',
            closeTrigger: '[data-close-quickview]',
            closedClass: 'hidden'
        });
        if (!overlay) { return; }

        var body = $('[data-quickview-body]');

        function render(product) {
            var sizes = (product.sizes || []).map(function (size) {
                return '<span class="flex h-9 min-w-9 items-center justify-center rounded-lg border px-2 text-xs font-semibold ' +
                    (size.in_stock ? 'border-stone-300' : 'border-stone-200 text-stone-300 line-through') +
                    '">' + size.code + '</span>';
            }).join('');

            var colors = (product.colors || []).map(function (color) {
                return '<span class="h-6 w-6 rounded-full border border-stone-300" title="' + color.name +
                    '" style="background-color:' + color.hex + '"></span>';
            }).join('');

            var priceBlock = product.on_sale
                ? '<span class="font-display text-3xl text-brand-600">$' + DIVISHAA.formatMoney(product.price) + '</span>' +
                  '<span class="text-lg text-stone-400 line-through">$' + DIVISHAA.formatMoney(product.base_price) + '</span>'
                : '<span class="font-display text-3xl">$' + DIVISHAA.formatMoney(product.price) + '</span>';

            body.innerHTML =
                '<div class="grid gap-6 sm:grid-cols-2">' +
                    '<div class="aspect-[3/4] overflow-hidden rounded-xl bg-sand">' +
                        '<img src="' + product.images[0] + '" alt="" class="h-full w-full object-cover">' +
                    '</div>' +
                    '<div class="flex flex-col">' +
                        '<p class="text-[11px] uppercase tracking-[0.18em] text-stone-400">' + product.category + '</p>' +
                        '<h2 class="mt-1.5 font-display text-3xl leading-tight">' + product.title + '</h2>' +
                        '<div class="mt-3 flex items-baseline gap-3">' + priceBlock + '</div>' +
                        '<p class="mt-4 text-sm leading-relaxed text-stone-600">' + product.description + '</p>' +
                        (colors ? '<div class="mt-5"><p class="mb-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-stone-500">Colours</p><div class="flex gap-2">' + colors + '</div></div>' : '') +
                        (sizes ? '<div class="mt-4"><p class="mb-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-stone-500">Sizes</p><div class="flex flex-wrap gap-2">' + sizes + '</div></div>' : '') +
                        '<div class="mt-auto flex flex-wrap gap-3 pt-6">' +
                            '<a href="' + product.url + '" class="btn-primary flex-1">View full details</a>' +
                            (product.in_stock
                                ? '<button type="button" data-add-to-cart data-dress-id="' + product.id + '" data-title="' + product.title + '" class="btn-outline">Add to bag</button>'
                                : '<span class="btn-outline pointer-events-none opacity-50">Sold out</span>') +
                        '</div>' +
                    '</div>' +
                '</div>';
        }

        document.addEventListener('click', function (event) {
            var trigger = event.target.closest('[data-quickview-open]');
            if (!trigger) { return; }
            event.preventDefault();

            var slug = trigger.getAttribute('data-slug');
            body.innerHTML = '<div class="flex h-64 items-center justify-center"><span class="spinner"></span></div>';
            overlay.open();

            DIVISHAA.get(DIVISHAA.urls.quickView.replace('SLUG', slug))
                .then(render)
                .catch(function () {
                    body.innerHTML = '<p class="py-16 text-center text-sm text-stone-500">Could not load that product. Please try again.</p>';
                });
        });

        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape') { overlay.close(); }
        });
    }

    /* ------------------------------------------------------- newsletter */
    function initNewsletter() {
        $$('[data-newsletter-form]').forEach(function (form) {
            form.addEventListener('submit', function (event) {
                event.preventDefault();
                var input = form.querySelector('input[name="email"]');
                var button = form.querySelector('button[type="submit"]');
                if (!input || !input.value.trim()) {
                    DIVISHAA.toast('Please enter your email address.', 'warning');
                    return;
                }

                var original = button ? button.textContent : '';
                if (button) { button.disabled = true; button.textContent = 'Subscribing...'; }

                DIVISHAA.post(form.action, { email: input.value.trim() })
                    .then(function (payload) {
                        DIVISHAA.toast(payload.message, 'success');
                        input.value = '';
                    })
                    .catch(function (payload) {
                        DIVISHAA.toast((payload && payload.message) || 'Something went wrong.', 'error');
                    })
                    .finally(function () {
                        if (button) { button.disabled = false; button.textContent = original; }
                    });
            });
        });
    }

    /* ------------------------------------------------------ form helpers */
    function initPasswordToggles() {
        $$('[data-toggle-password]').forEach(function (button) {
            button.addEventListener('click', function () {
                var field = document.getElementById(button.getAttribute('data-toggle-password'));
                if (!field) { return; }
                var hidden = field.type === 'password';
                field.type = hidden ? 'text' : 'password';
                button.textContent = hidden ? 'Hide' : 'Show';
            });
        });
    }

    function initPasswordStrength() {
        $$('[data-password-strength-for]').forEach(function (meter) {
            var field = document.getElementById(meter.getAttribute('data-password-strength-for'));
            if (!field) { return; }

            field.addEventListener('input', function () {
                var value = field.value;
                var score = 0;
                if (value.length >= 8) { score += 1; }
                if (value.length >= 12) { score += 1; }
                if (/[a-z]/.test(value) && /[A-Z]/.test(value)) { score += 1; }
                if (/\d/.test(value)) { score += 1; }
                if (/[^\w\s]/.test(value)) { score += 1; }

                var percent = Math.min(100, score * 20);
                meter.style.width = percent + '%';
                meter.classList.remove('bg-brand-500', 'bg-amber-500', 'bg-emerald-500');
                meter.classList.add(percent < 40 ? 'bg-brand-500' : percent < 80 ? 'bg-amber-500' : 'bg-emerald-500');
            });
        });
    }

    /** Forms carrying data-confirm ask before they submit. */
    function initConfirmForms() {
        document.addEventListener('submit', function (event) {
            var form = event.target.closest('form[data-confirm]');
            if (!form) { return; }
            if (!window.confirm(form.getAttribute('data-confirm'))) {
                event.preventDefault();
            }
        });
    }

    /* --------------------------------------------------- size guide units */
    function initUnitToggle() {
        var toggle = $('[data-unit-toggle]');
        if (!toggle) { return; }

        toggle.addEventListener('click', function (event) {
            var button = event.target.closest('[data-unit]');
            if (!button) { return; }

            var unit = button.getAttribute('data-unit');
            $$('[data-unit]', toggle).forEach(function (other) {
                var active = other === button;
                other.classList.toggle('bg-ink', active);
                other.classList.toggle('text-white', active);
                other.classList.toggle('text-stone-500', !active);
            });

            $$('[data-cm]').forEach(function (cell) {
                cell.textContent = cell.getAttribute(unit === 'cm' ? 'data-cm' : 'data-in');
            });
        });
    }

    /* ------------------------------------------------------------- boot */
    function init() {
        flushServerMessages();
        initHeader();
        initAnnouncement();
        initDropdowns();
        initAccordions();
        initReveals();
        initBackToTop();
        initCountdowns();
        initSearch();
        initMobileMenu();
        initQuickView();
        initNewsletter();
        initPasswordToggles();
        initPasswordStrength();
        initConfirmForms();
        initUnitToggle();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
