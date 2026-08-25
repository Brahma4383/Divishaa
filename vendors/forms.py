from django import forms
from django.forms import inlineformset_factory

from store.models import Dress, DressVariant

from .models import Vendor

INPUT_CLASSES = (
    "w-full rounded-lg border border-stone-300 bg-white px-4 py-3 text-sm text-stone-800 "
    "placeholder-stone-400 transition focus:border-brand-500 focus:outline-none focus:ring-2 "
    "focus:ring-brand-500/30"
)

FILE_CLASSES = (
    "w-full rounded-lg border border-dashed border-stone-300 bg-white px-4 py-3 text-sm "
    "text-stone-600 file:mr-4 file:rounded-full file:border-0 file:bg-ink file:px-4 "
    "file:py-2 file:text-xs file:font-semibold file:uppercase file:tracking-wider "
    "file:text-white hover:file:bg-brand-500"
)


class VendorSignupForm(forms.ModelForm):
    """Collected when a signed-in shopper decides to start selling."""

    agree = forms.BooleanField(
        required=True,
        label='I confirm I own the rights to the products and imagery I list.',
    )

    class Meta:
        model = Vendor
        fields = ['shop_name', 'tagline', 'description', 'contact_email', 'phone', 'city', 'state', 'country']
        widgets = {
            'shop_name': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Gulmohar Atelier'}),
            'tagline': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Hand-embroidered occasion wear'}),
            'description': forms.Textarea(attrs={
                'class': INPUT_CLASSES, 'rows': 5,
                'placeholder': 'Tell shoppers who you are, what you make and how you make it.',
            }),
            'contact_email': forms.EmailInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'orders@yourshop.com'}),
            'phone': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': '+91 98765 43210'}),
            'city': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'City'}),
            'state': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'State / Province'}),
            'country': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Country'}),
        }

    def clean_shop_name(self):
        name = self.cleaned_data['shop_name'].strip()
        if Vendor.objects.filter(shop_name__iexact=name).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('That shop name is taken. Try another.')
        return name


class VendorProfileForm(forms.ModelForm):
    """Shop settings, editable by the vendor at any time."""

    class Meta:
        model = Vendor
        fields = [
            'shop_name', 'tagline', 'description', 'logo', 'banner',
            'contact_email', 'phone', 'city', 'state', 'country',
        ]
        widgets = {
            'shop_name': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'tagline': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'description': forms.Textarea(attrs={'class': INPUT_CLASSES, 'rows': 5}),
            'logo': forms.ClearableFileInput(attrs={'class': FILE_CLASSES, 'accept': 'image/*'}),
            'banner': forms.ClearableFileInput(attrs={'class': FILE_CLASSES, 'accept': 'image/*'}),
            'contact_email': forms.EmailInput(attrs={'class': INPUT_CLASSES}),
            'phone': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'city': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'state': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'country': forms.TextInput(attrs={'class': INPUT_CLASSES}),
        }

    def clean_shop_name(self):
        name = self.cleaned_data['shop_name'].strip()
        if Vendor.objects.filter(shop_name__iexact=name).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('That shop name is taken. Try another.')
        return name


class DressForm(forms.ModelForm):
    """
    Vendor-facing product form.

    Deliberately excludes ``vendor`` and ``is_featured``: ownership is set from
    the signed-in shop, and homepage promotion stays a staff decision.
    """

    class Meta:
        model = Dress
        fields = [
            'title', 'category', 'short_description', 'description',
            'base_price', 'sale_price', 'primary_image', 'image_url',
            'fabric', 'care_instructions', 'is_available', 'is_new_arrival',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Aurelia Silk Slip Gown'}),
            'category': forms.Select(attrs={'class': INPUT_CLASSES}),
            'short_description': forms.TextInput(attrs={
                'class': INPUT_CLASSES, 'placeholder': 'One line shoppers see on the product card.',
            }),
            'description': forms.Textarea(attrs={
                'class': INPUT_CLASSES, 'rows': 6,
                'placeholder': 'Fit, fabric, finish, and anything a shopper should know before buying.',
            }),
            'base_price': forms.NumberInput(attrs={'class': INPUT_CLASSES, 'step': '0.01', 'min': '0'}),
            'sale_price': forms.NumberInput(attrs={'class': INPUT_CLASSES, 'step': '0.01', 'min': '0'}),
            'primary_image': forms.ClearableFileInput(attrs={'class': FILE_CLASSES, 'accept': 'image/*'}),
            'image_url': forms.URLInput(attrs={
                'class': INPUT_CLASSES, 'placeholder': 'https://... (used only if no file is uploaded)',
            }),
            'fabric': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': '100% mulberry silk'}),
            'care_instructions': forms.Textarea(attrs={'class': INPUT_CLASSES, 'rows': 3}),
        }

    def clean(self):
        cleaned = super().clean()
        base_price = cleaned.get('base_price')
        sale_price = cleaned.get('sale_price')

        if base_price is not None and base_price <= 0:
            self.add_error('base_price', 'Price must be greater than zero.')

        if sale_price is not None and base_price is not None and sale_price >= base_price:
            self.add_error('sale_price', 'The sale price must be lower than the regular price.')

        # A product with neither an upload nor a URL would render a placeholder.
        if not cleaned.get('primary_image') and not cleaned.get('image_url'):
            self.add_error('primary_image', 'Upload a photo (or paste an image URL) for this product.')

        return cleaned


class DressVariantForm(forms.ModelForm):
    class Meta:
        model = DressVariant
        fields = ['color_name', 'color_hex', 'size', 'stock_quantity', 'variant_image']
        widgets = {
            'color_name': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Ivory'}),
            'color_hex': forms.TextInput(attrs={
                'class': 'h-11 w-full rounded-lg border border-stone-300 bg-white px-2', 'type': 'color',
            }),
            'size': forms.Select(attrs={'class': INPUT_CLASSES}),
            'stock_quantity': forms.NumberInput(attrs={'class': INPUT_CLASSES, 'min': '0'}),
            'variant_image': forms.ClearableFileInput(attrs={'class': FILE_CLASSES, 'accept': 'image/*'}),
        }


DressVariantFormSet = inlineformset_factory(
    Dress,
    DressVariant,
    form=DressVariantForm,
    extra=3,
    can_delete=True,
)


class OrderItemStatusForm(forms.Form):
    """Used by the dashboard to move one of a vendor's lines along."""
    item_id = forms.IntegerField(widget=forms.HiddenInput)
    fulfilment_status = forms.ChoiceField(choices=[])

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from cart.models import OrderItem
        self.fields['fulfilment_status'].choices = OrderItem.FULFILMENT_CHOICES
