/* =============================================================================
   Divishaa Couture - cart.js
   Session cart over AJAX: add, update, remove, the slide-in drawer, the header
   badge and the wishlist toggle.
   ========================================================================== */
(function () {
    'use strict';

    var DIVISHAA = window.DIVISHAA = window.DIVISHAA || {};
    var $ = DIVISHAA.$ || function (s, c) { return (c || document).querySelector(s); };
    var $$ = DIVISHAA.$$ || function (s, c) {
        return Array.prototype.slice.call((c || document).querySelectorAll(s));
    };

    var drawer = null;

    /* ------------------------------------------------------------- drawer */
    function initDrawer() {
        drawer = DIVISHAA.createOverlay({
            overlay: '[data-cart-overlay]',
            panel: '[data-cart-panel]',
            backdrop: '[data-cart-backdrop]',
            openTrigger: '[data-open-cart]',
            closeTrigger: '[data-close-cart]',
            closedClass: 'translate-x-full'
        });

        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape' && drawer) { drawer.close(); }
        });

        DIVISHAA.cartDrawer = drawer;
    }

    /* -------------------------------------------------------------- badge */
    function syncBadge(count) {
        var badge = $('[data-cart-badge]');
        if (!badge) { return; }
        badge.textContent = count;
        badge.classList.toggle('hidden', !count);

        if (count) {
            badge.classList.add('badge-pop');
            setTimeout(function () { badge.classList.remove('badge-pop'); }, 400);
        }
    }

    function syncWishlistBadge(count) {
        var badge = $('[data-wishlist-badge]');
        if (!badge) { return; }
        badge.textContent = count;
        badge.classList.toggle('hidden', !count);
    }

    /** Re-render the drawer body with markup rendered by Django. */
    function renderDrawer(html) {
        var body = $('[data-cart-drawer-body]');
        if (body && html) { body.innerHTML = html; }
    }

    /**
     * Apply a cart snapshot: badge, drawer markup and any totals on the page.
     * The full cart page is reloaded instead, so its layout stays authoritative.
     */
    function applySnapshot(payload, options) {
        options = options || {};
        syncBadge(payload.count);
        renderDrawer(payload.drawer_html);

        if (payload.message && !options.silent) {
            DIVISHAA.toast(payload.message, 'success');
        }
        if (options.openDrawer && drawer) {
            drawer.open();
        }
        if (options.reloadPage && $('[data-cart-page]')) {
            window.location.reload();
        }
    }

    /* ------------------------------------------------------------- add */
    function addToCart(dressId, payload, options) {
        var url = DIVISHAA.urls.cartAdd.replace(/\/0\/$/, '/' + dressId + '/');
        return DIVISHAA.post(url, payload || {})
            .then(function (snapshot) {
                applySnapshot(snapshot, options);
                return snapshot;
            })
            .catch(function () {
                DIVISHAA.toast('Could not add that to your bag. Please try again.', 'error');
            });
    }

    DIVISHAA.addToCart = addToCart;

    function initAddButtons() {
        document.addEventListener('click', function (event) {
            var button = event.target.closest('[data-add-to-cart]');
            if (!button) { return; }
            event.preventDefault();

            var dressId = button.getAttribute('data-dress-id');
            if (!dressId) { return; }

            button.disabled = true;
            button.classList.add('is-busy');

            addToCart(dressId, {
                quantity: button.getAttribute('data-quantity') || 1,
                size: button.getAttribute('data-size') || '',
                color: button.getAttribute('data-color') || ''
            }, { openDrawer: true }).finally(function () {
                button.disabled = false;
                button.classList.remove('is-busy');
            });
        });
    }

    /** The product page posts a real form; intercept it so the drawer opens. */
    function initAddForms() {
        $$('[data-add-form]').forEach(function (form) {
            form.addEventListener('submit', function (event) {
                event.preventDefault();

                var sizeGroup = form.querySelector('[data-size-group]');
                if (sizeGroup && !form.querySelector('[data-size-input]:checked')) {
                    var error = form.querySelector('[data-size-error]');
                    if (error) { error.classList.remove('hidden'); }
                    DIVISHAA.toast('Please choose a size first.', 'warning');
                    return;
                }

                var button = form.querySelector('[data-add-submit]');
                var original = button ? button.innerHTML : '';
                if (button) { button.disabled = true; button.textContent = 'Adding...'; }

                var data = new FormData(form);
                fetch(form.action, {
                    method: 'POST',
                    body: data,
                    credentials: 'same-origin',
                    headers: {
                        'X-CSRFToken': DIVISHAA.getCsrfToken(),
                        'X-Requested-With': 'XMLHttpRequest'
                    }
                })
                    .then(function (response) { return response.json(); })
                    .then(function (snapshot) { applySnapshot(snapshot, { openDrawer: true }); })
                    .catch(function () { DIVISHAA.toast('Could not add that to your bag.', 'error'); })
                    .finally(function () {
                        if (button) { button.disabled = false; button.innerHTML = original; }
                    });
            });
        });
    }

    /* --------------------------------------------------- update / remove */
    function initLineControls() {
        document.addEventListener('click', function (event) {
            var stepButton = event.target.closest('[data-cart-step]');
            var removeButton = event.target.closest('[data-cart-remove]');

            if (stepButton) {
                event.preventDefault();
                var delta = parseInt(stepButton.getAttribute('data-cart-step'), 10);
                var current = parseInt(stepButton.getAttribute('data-quantity'), 10) || 1;
                var next = Math.max(0, Math.min(10, current + delta));

                stepButton.disabled = true;
                DIVISHAA.post(DIVISHAA.urls.cartUpdate, {
                    key: stepButton.getAttribute('data-key'),
                    quantity: next
                })
                    .then(function (snapshot) {
                        applySnapshot(snapshot, { silent: true, reloadPage: true });
                    })
                    .catch(function () { DIVISHAA.toast('Could not update your bag.', 'error'); })
                    .finally(function () { stepButton.disabled = false; });
                return;
            }

            if (removeButton) {
                event.preventDefault();
                var line = removeButton.closest('[data-cart-line]');
                if (line) { line.classList.add('is-removing'); }

                DIVISHAA.post(DIVISHAA.urls.cartRemove, { key: removeButton.getAttribute('data-key') })
                    .then(function (snapshot) {
                        applySnapshot(snapshot, { reloadPage: true });
                    })
                    .catch(function () {
                        if (line) { line.classList.remove('is-removing'); }
                        DIVISHAA.toast('Could not remove that item.', 'error');
                    });
            }
        });
    }

    /* --------------------------------------------------------- wishlist */
    function initWishlist() {
        document.addEventListener('click', function (event) {
            var button = event.target.closest('[data-wishlist-toggle]');
            if (!button) { return; }
            event.preventDefault();

            var dressId = button.getAttribute('data-dress-id');
            button.disabled = true;

            DIVISHAA.post(DIVISHAA.urls.wishlistToggle, { dress_id: dressId })
                .then(function (payload) {
                    button.classList.toggle('is-saved', payload.saved);
                    button.classList.toggle('text-brand-500', payload.saved);
                    button.setAttribute('aria-pressed', payload.saved ? 'true' : 'false');

                    var icon = button.querySelector('svg');
                    if (icon) { icon.setAttribute('fill', payload.saved ? 'currentColor' : 'none'); }

                    syncWishlistBadge(payload.count);
                    DIVISHAA.toast(payload.message, payload.saved ? 'success' : 'info');

                    // On the wishlist page a removal should drop the card.
                    if (!payload.saved && document.body.getAttribute('data-page') === 'wishlist') {
                        window.location.reload();
                    }
                })
                .catch(function () { DIVISHAA.toast('Could not update your wishlist.', 'error'); })
                .finally(function () { button.disabled = false; });
        });
    }

    /* ----------------------------------------------------------- refresh */
    /** Pull a fresh snapshot on load so a cached page never shows a stale badge. */
    function hydrate() {
        if (!DIVISHAA.urls.cartData) { return; }
        DIVISHAA.get(DIVISHAA.urls.cartData)
            .then(function (snapshot) {
                syncBadge(snapshot.count);
                renderDrawer(snapshot.drawer_html);
            })
            .catch(function () { /* offline is fine, the server-rendered markup stands */ });
    }

    function init() {
        initDrawer();
        initAddButtons();
        initAddForms();
        initLineControls();
        initWishlist();

        // Only refresh when the page was restored from the back/forward cache.
        window.addEventListener('pageshow', function (event) {
            if (event.persisted) { hydrate(); }
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
