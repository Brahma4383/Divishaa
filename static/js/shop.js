/* =============================================================================
   Divishaa Couture - shop.js
   Live product filtering. Filter changes update the URL and swap the grid via
   the products API, so every state stays shareable and the back button works.
   ========================================================================== */
(function () {
    'use strict';

    var DIVISHAA = window.DIVISHAA = window.DIVISHAA || {};
    var $ = DIVISHAA.$ || function (s, c) { return (c || document).querySelector(s); };
    var $$ = DIVISHAA.$$ || function (s, c) {
        return Array.prototype.slice.call((c || document).querySelectorAll(s));
    };

    var listing = null;
    var form = null;
    var results = null;
    var paginationSlot = null;
    var resultCount = null;
    var endpoint = '';
    var scope = '';
    var currentRequest = 0;

    /* ------------------------------------------------------- query state */
    /** Collect every active filter from the sidebar form plus page/sort. */
    function collectParams(page) {
        var params = new URLSearchParams();

        if (form) {
            $$('input, select', form).forEach(function (field) {
                if (field.hasAttribute('data-price-slider')) { return; }
                if (!field.name || field.disabled) { return; }
                if ((field.type === 'checkbox' || field.type === 'radio') && !field.checked) { return; }
                if (!String(field.value).trim()) { return; }
                params.append(field.name, field.value);
            });
        }

        var sortSelect = $('[data-sort-select]');
        if (sortSelect) {
            params.delete('sort');
            params.set('sort', sortSelect.value);
        }

        if (page && page > 1) { params.set('page', page); }
        return params;
    }

    function setBusy(state) {
        if (!results) { return; }
        results.classList.toggle('opacity-40', state);
        results.classList.toggle('pointer-events-none', state);
    }

    /* ------------------------------------------------------------ fetch */
    function load(page, pushState) {
        if (!endpoint || !results) { return; }

        var params = collectParams(page);
        var requestId = ++currentRequest;

        setBusy(true);

        var apiParams = new URLSearchParams(params.toString());
        if (scope) { apiParams.set('scope', scope); }

        DIVISHAA.get(endpoint + '?' + apiParams.toString())
            .then(function (payload) {
                if (requestId !== currentRequest) { return; }

                results.innerHTML = payload.html;
                if (paginationSlot) { paginationSlot.innerHTML = payload.pagination || ''; }
                if (resultCount) { resultCount.textContent = payload.count; }

                if (pushState !== false) {
                    var query = params.toString();
                    var url = window.location.pathname + (query ? '?' + query : '');
                    window.history.pushState({ shopFilters: true }, '', url);
                }
            })
            .catch(function () {
                DIVISHAA.toast('Could not load products. Please try again.', 'error');
            })
            .finally(function () {
                if (requestId === currentRequest) { setBusy(false); }
            });
    }

    /* --------------------------------------------------- debounce helper */
    function debounce(fn, wait) {
        var timer = null;
        return function () {
            var args = arguments;
            clearTimeout(timer);
            timer = setTimeout(function () { fn.apply(null, args); }, wait);
        };
    }

    /* ------------------------------------------------------------ wiring */
    function initFilterForm() {
        if (!form) { return; }

        // The form only submits normally when JavaScript is unavailable.
        form.addEventListener('submit', function (event) {
            event.preventDefault();
            load(1);
        });

        var debouncedLoad = debounce(function () { load(1); }, 350);

        form.addEventListener('change', function (event) {
            if (event.target.hasAttribute('data-price-slider')) { return; }
            load(1);
        });

        // Free-text price boxes wait for a pause in typing.
        $$('input[type="number"]', form).forEach(function (input) {
            input.addEventListener('input', debouncedLoad);
        });
    }

    function initPriceSlider() {
        var slider = $('[data-price-slider]');
        if (!slider || !form) { return; }

        var output = $('[data-price-slider-output]');
        var maxInput = form.querySelector('input[name="max_price"]');

        slider.addEventListener('input', function () {
            if (output) { output.textContent = '$' + slider.value; }
        });

        slider.addEventListener('change', function () {
            if (maxInput) { maxInput.value = slider.value; }
            load(1);
        });
    }

    function initSort() {
        var select = $('[data-sort-select]');
        if (!select) { return; }

        select.addEventListener('change', function () {
            var mirror = $('[data-sort-mirror]');
            if (mirror) { mirror.value = select.value; }
            load(1);
        });
    }

    function initPagination() {
        document.addEventListener('click', function (event) {
            var link = event.target.closest('[data-pagination] a[data-page]');
            if (!link || !paginationSlot || !paginationSlot.contains(link)) { return; }

            event.preventDefault();
            load(parseInt(link.getAttribute('data-page'), 10));

            var top = listing.getBoundingClientRect().top + window.scrollY - 120;
            window.scrollTo({ top: top, behavior: 'smooth' });
        });
    }

    function initMobileRail() {
        var rail = $('[data-filter-rail]');
        var backdrop = $('[data-filter-backdrop]');
        if (!rail) { return; }

        function open() {
            rail.classList.remove('-translate-x-full');
            if (backdrop) {
                backdrop.classList.remove('opacity-0', 'pointer-events-none');
            }
            document.body.style.overflow = 'hidden';
        }

        function close() {
            rail.classList.add('-translate-x-full');
            if (backdrop) {
                backdrop.classList.add('opacity-0');
                setTimeout(function () { backdrop.classList.add('pointer-events-none'); }, 300);
            }
            document.body.style.overflow = '';
        }

        $$('[data-open-filters]').forEach(function (button) {
            button.addEventListener('click', open);
        });
        document.addEventListener('click', function (event) {
            if (event.target.closest('[data-close-filters]')) { close(); }
        });
        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape') { close(); }
        });
    }

    /** Browser back/forward should restore the previous filter state. */
    function initHistory() {
        window.addEventListener('popstate', function () {
            var params = new URLSearchParams(window.location.search);
            syncFormFromParams(params);
            load(parseInt(params.get('page'), 10) || 1, false);
        });
    }

    function syncFormFromParams(params) {
        if (!form) { return; }

        $$('input[type="checkbox"]', form).forEach(function (box) {
            box.checked = params.getAll(box.name).indexOf(box.value) !== -1;
        });
        $$('input[type="number"]', form).forEach(function (input) {
            input.value = params.get(input.name) || '';
        });

        var sortSelect = $('[data-sort-select]');
        if (sortSelect) { sortSelect.value = params.get('sort') || 'featured'; }
    }

    /* ------------------------------------------------------------- boot */
    function init() {
        listing = $('[data-listing]');
        if (!listing) { return; }

        form = $('[data-filter-form]');
        results = $('[data-results]', listing);
        paginationSlot = $('[data-pagination-slot]', listing);
        resultCount = $('[data-result-count]');
        endpoint = listing.getAttribute('data-endpoint') || '';
        scope = listing.getAttribute('data-scope') || '';

        initFilterForm();
        initPriceSlider();
        initSort();
        initPagination();
        initMobileRail();
        initHistory();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
