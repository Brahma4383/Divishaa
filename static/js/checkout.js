/* =============================================================================
   Divishaa Couture - checkout.js
   Inline validation and a double-submit guard. The server revalidates
   everything; this only makes mistakes visible sooner.
   ========================================================================== */
(function () {
    'use strict';

    var DIVISHAA = window.DIVISHAA = window.DIVISHAA || {};
    var $ = DIVISHAA.$ || function (s, c) { return (c || document).querySelector(s); };
    var $$ = DIVISHAA.$$ || function (s, c) {
        return Array.prototype.slice.call((c || document).querySelectorAll(s));
    };

    var REQUIRED = [
        'first_name', 'last_name', 'email', 'phone',
        'address_line1', 'city', 'state', 'postal_code', 'country'
    ];

    function fieldError(field, message) {
        clearError(field);
        if (!message) { return; }

        field.classList.add('border-brand-500', 'ring-2', 'ring-brand-500/20');
        var note = document.createElement('p');
        note.className = 'mt-1 text-xs text-brand-600';
        note.setAttribute('data-client-error', '');
        note.textContent = message;
        field.parentNode.appendChild(note);
    }

    function clearError(field) {
        field.classList.remove('border-brand-500', 'ring-2', 'ring-brand-500/20');
        var existing = field.parentNode.querySelector('[data-client-error]');
        if (existing) { existing.remove(); }
    }

    function validateField(field) {
        var value = (field.value || '').trim();

        if (REQUIRED.indexOf(field.name) !== -1 && !value) {
            fieldError(field, 'This field is required.');
            return false;
        }
        if (field.name === 'email' && value && !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(value)) {
            fieldError(field, 'Enter a valid email address.');
            return false;
        }
        if (field.name === 'phone' && value && value.replace(/\D/g, '').length < 8) {
            fieldError(field, 'Enter a phone number we can reach you on.');
            return false;
        }

        clearError(field);
        return true;
    }

    function init() {
        var form = $('[data-checkout-form]');
        if (!form) { return; }

        var fields = $$('input[name], textarea[name]', form).filter(function (field) {
            return field.type !== 'hidden' && field.type !== 'radio';
        });

        fields.forEach(function (field) {
            field.addEventListener('blur', function () { validateField(field); });
            field.addEventListener('input', function () {
                if (field.parentNode.querySelector('[data-client-error]')) { validateField(field); }
            });
        });

        form.addEventListener('submit', function (event) {
            var firstInvalid = null;

            fields.forEach(function (field) {
                if (!validateField(field) && !firstInvalid) { firstInvalid = field; }
            });

            if (firstInvalid) {
                event.preventDefault();
                firstInvalid.focus();
                firstInvalid.scrollIntoView({ behavior: 'smooth', block: 'center' });
                DIVISHAA.toast('Please complete the highlighted fields.', 'warning');
                return;
            }

            var button = $('[data-place-order]', form);
            if (button) {
                button.disabled = true;
                button.textContent = 'Placing order...';
            }
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
