/* =============================================================================
   Divishaa Couture - product.js
   Product detail interactions: gallery, colour/size selection, quantity
   stepper, star rating input and the sticky mobile buy bar.
   ========================================================================== */
(function () {
    'use strict';

    var DIVISHAA = window.DIVISHAA = window.DIVISHAA || {};
    var $ = DIVISHAA.$ || function (s, c) { return (c || document).querySelector(s); };
    var $$ = DIVISHAA.$$ || function (s, c) {
        return Array.prototype.slice.call((c || document).querySelectorAll(s));
    };

    /* ---------------------------------------------------------- gallery */
    function initGallery() {
        var main = $('[data-gallery-main]');
        if (!main) { return; }

        var thumbs = $$('[data-gallery-thumb]');

        function select(image, activeThumb) {
            main.style.opacity = '0';
            setTimeout(function () {
                main.src = image;
                main.style.opacity = '1';
            }, 140);

            thumbs.forEach(function (thumb) {
                var active = thumb === activeThumb;
                thumb.classList.toggle('border-ink', active);
                thumb.classList.toggle('border-transparent', !active);
            });
        }

        main.style.transition = 'opacity 140ms ease';

        thumbs.forEach(function (thumb) {
            thumb.addEventListener('click', function () {
                select(thumb.getAttribute('data-image'), thumb);
            });
        });

        // Arrow keys step through the gallery.
        document.addEventListener('keydown', function (event) {
            if (!thumbs.length) { return; }
            if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') { return; }
            if (/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) { return; }

            var currentIndex = thumbs.findIndex(function (thumb) {
                return thumb.classList.contains('border-ink');
            });
            if (currentIndex < 0) { currentIndex = 0; }

            var nextIndex = event.key === 'ArrowRight'
                ? (currentIndex + 1) % thumbs.length
                : (currentIndex - 1 + thumbs.length) % thumbs.length;

            select(thumbs[nextIndex].getAttribute('data-image'), thumbs[nextIndex]);
        });

        DIVISHAA.selectGalleryImage = function (image) { select(image, null); };
    }

    /** Click-to-zoom with the cursor acting as the transform origin. */
    function initZoom() {
        var stage = $('[data-gallery-stage]');
        var main = $('[data-gallery-main]');
        var button = $('[data-gallery-zoom]');
        if (!stage || !main) { return; }

        var zoomed = false;

        function setZoom(state) {
            zoomed = state;
            main.style.transform = state ? 'scale(1.9)' : '';
            main.style.cursor = state ? 'zoom-out' : 'zoom-in';
            if (!state) { main.style.transformOrigin = 'center center'; }
        }

        main.addEventListener('click', function () { setZoom(!zoomed); });
        if (button) {
            button.addEventListener('click', function (event) {
                event.stopPropagation();
                setZoom(!zoomed);
            });
        }

        stage.addEventListener('mousemove', function (event) {
            if (!zoomed) { return; }
            var box = stage.getBoundingClientRect();
            var x = ((event.clientX - box.left) / box.width) * 100;
            var y = ((event.clientY - box.top) / box.height) * 100;
            main.style.transformOrigin = x + '% ' + y + '%';
        });

        stage.addEventListener('mouseleave', function () {
            if (zoomed) { setZoom(false); }
        });
    }

    /* ------------------------------------------------------ colour swap */
    function initColorSwatches() {
        var label = $('[data-color-label]');

        $$('[data-color-input]').forEach(function (input) {
            input.addEventListener('change', function () {
                if (label) { label.textContent = input.value; }

                var image = input.getAttribute('data-image');
                if (image && DIVISHAA.selectGalleryImage) {
                    DIVISHAA.selectGalleryImage(image);
                }
            });
        });
    }

    /* ------------------------------------------------------------ sizes */
    function initSizes() {
        var error = $('[data-size-error]');
        $$('[data-size-input]').forEach(function (input) {
            input.addEventListener('change', function () {
                if (error) { error.classList.add('hidden'); }
            });
        });
    }

    /* --------------------------------------------------------- quantity */
    function initQuantity() {
        var input = $('[data-qty-input]');
        if (!input) { return; }

        $$('[data-qty-step]').forEach(function (button) {
            button.addEventListener('click', function () {
                var delta = parseInt(button.getAttribute('data-qty-step'), 10);
                var next = (parseInt(input.value, 10) || 1) + delta;
                input.value = Math.max(1, Math.min(10, next));
            });
        });

        input.addEventListener('change', function () {
            var value = parseInt(input.value, 10) || 1;
            input.value = Math.max(1, Math.min(10, value));
        });
    }

    /* ------------------------------------------------------ star rating */
    function initStarInput() {
        var group = $('[data-star-input]');
        if (!group) { return; }

        var labels = $$('label', group);

        function paint(uptoIndex) {
            // The group is rendered in reverse, so "later" labels are lower ratings.
            labels.forEach(function (label, index) {
                var star = label.querySelector('svg');
                if (!star) { return; }
                star.classList.toggle('text-amber-400', index >= uptoIndex);
                star.classList.toggle('text-stone-200', index < uptoIndex);
            });
        }

        function paintFromChecked() {
            var checkedIndex = labels.findIndex(function (label) {
                var input = label.querySelector('input');
                return input && input.checked;
            });
            paint(checkedIndex < 0 ? labels.length : checkedIndex);
        }

        labels.forEach(function (label, index) {
            label.addEventListener('mouseenter', function () { paint(index); });
            label.addEventListener('click', function () { setTimeout(paintFromChecked, 0); });
        });

        group.addEventListener('mouseleave', paintFromChecked);
        paintFromChecked();
    }

    /* ------------------------------------------------- sticky mobile bar */
    function initStickyBar() {
        var bar = $('[data-sticky-buy]');
        var form = $('[data-add-form]');
        if (!bar || !form) { return; }

        var submit = $('[data-add-submit]', form);

        if ('IntersectionObserver' in window) {
            var observer = new IntersectionObserver(function (entries) {
                entries.forEach(function (entry) {
                    var show = !entry.isIntersecting && entry.boundingClientRect.top < 0;
                    bar.classList.toggle('translate-y-full', !show);
                    bar.classList.toggle('pointer-events-none', !show);
                    // Lifts the back-to-top button and toasts clear of the bar
                    // (see .has-sticky-bar in style.css).
                    document.body.classList.toggle('has-sticky-bar', show);
                });
            }, { threshold: 0 });
            observer.observe(form);
        }

        var stickyAdd = $('[data-sticky-add]', bar);
        if (stickyAdd && submit) {
            stickyAdd.addEventListener('click', function () {
                // Reuse the real form so size validation still applies.
                form.requestSubmit ? form.requestSubmit() : submit.click();
            });
        }
    }

    /* ------------------------------------------------------------- boot */
    function init() {
        if (!$('[data-product]')) { return; }
        initGallery();
        initZoom();
        initColorSwatches();
        initSizes();
        initQuantity();
        initStarInput();
        initStickyBar();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
