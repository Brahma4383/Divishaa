from django import forms

from .models import Order

INPUT_CLASSES = (
    "w-full rounded-lg border border-stone-300 bg-white px-4 py-3 text-sm text-stone-800 "
    "placeholder-stone-400 transition focus:border-rose-500 focus:outline-none focus:ring-2 "
    "focus:ring-rose-500/30"
)

SELECT_CLASSES = (
    "w-full rounded-lg border border-stone-300 bg-white px-4 py-3 text-sm text-stone-800 "
    "transition focus:border-rose-500 focus:outline-none focus:ring-2 focus:ring-rose-500/30"
)


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = [
            'first_name', 'last_name', 'email', 'phone',
            'address_line1', 'address_line2', 'city', 'state',
            'postal_code', 'country', 'payment_method', 'order_notes',
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Jane', 'autocomplete': 'given-name'}),
            'last_name': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Doe', 'autocomplete': 'family-name'}),
            'email': forms.EmailInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'you@example.com', 'autocomplete': 'email'}),
            'phone': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': '+91 98765 43210', 'autocomplete': 'tel'}),
            'address_line1': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Street address', 'autocomplete': 'address-line1'}),
            'address_line2': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Apartment, suite, unit (optional)'}),
            'city': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'City', 'autocomplete': 'address-level2'}),
            'state': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'State / Province'}),
            'postal_code': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': '560001', 'autocomplete': 'postal-code'}),
            'country': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Country'}),
            'payment_method': forms.RadioSelect(attrs={'class': 'peer sr-only'}),
            'order_notes': forms.Textarea(attrs={
                'class': INPUT_CLASSES, 'rows': 3,
                'placeholder': 'Delivery notes, gift message, preferred time...',
            }),
        }

    def clean_phone(self):
        phone = self.cleaned_data['phone'].strip()
        digits = ''.join(character for character in phone if character.isdigit())
        if len(digits) < 8:
            raise forms.ValidationError('Enter a phone number we can reach you on.')
        return phone

    def clean_postal_code(self):
        return self.cleaned_data['postal_code'].strip().upper()
