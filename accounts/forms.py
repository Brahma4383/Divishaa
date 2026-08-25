from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import Profile

INPUT_CLASSES = (
    "w-full rounded-lg border border-stone-300 bg-white px-4 py-3 text-sm text-stone-800 "
    "placeholder-stone-400 transition focus:border-rose-500 focus:outline-none focus:ring-2 "
    "focus:ring-rose-500/30"
)


class RegisterForm(UserCreationForm):
    first_name = forms.CharField(
        max_length=60, required=True,
        widget=forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Jane'}),
    )
    last_name = forms.CharField(
        max_length=60, required=False,
        widget=forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Doe'}),
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'you@example.com'}),
    )
    newsletter_opt_in = forms.BooleanField(
        required=False, initial=True, label='Email me new arrivals and private sales',
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'email', 'password1', 'password2']
        widgets = {
            'username': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'janedoe'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ('password1', 'password2'):
            self.fields[name].widget.attrs.update({
                'class': INPUT_CLASSES, 'placeholder': '••••••••',
            })
        self.fields['username'].widget.attrs.update({'class': INPUT_CLASSES})

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data.get('last_name', '')
        if commit:
            user.save()
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.newsletter_opt_in = self.cleaned_data.get('newsletter_opt_in', False)
            profile.save()
        return user


class StoreLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': INPUT_CLASSES, 'placeholder': 'Username or email', 'autofocus': True,
        }),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': INPUT_CLASSES, 'placeholder': '••••••••'}),
    )

    def clean_username(self):
        """Allow signing in with an email address as well as a username."""
        identifier = self.cleaned_data['username'].strip()
        if '@' in identifier:
            user = User.objects.filter(email__iexact=identifier).first()
            if user:
                return user.username
        return identifier


class ForgotPasswordForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': INPUT_CLASSES, 'placeholder': 'you@example.com', 'autofocus': True,
        }),
    )

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if not User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('No account found with this email.')
        return email


class ResetPasswordForm(forms.Form):
    otp = forms.CharField(
        label='OTP', max_length=6,
        widget=forms.TextInput(attrs={
            'class': INPUT_CLASSES, 'placeholder': '6-digit code',
            'autofocus': True, 'inputmode': 'numeric', 'autocomplete': 'one-time-code',
        }),
    )
    new_password1 = forms.CharField(
        label='New password',
        widget=forms.PasswordInput(attrs={'class': INPUT_CLASSES, 'placeholder': '••••••••'}),
    )
    new_password2 = forms.CharField(
        label='Confirm new password',
        widget=forms.PasswordInput(attrs={'class': INPUT_CLASSES, 'placeholder': '••••••••'}),
    )

    def clean(self):
        cleaned = super().clean()
        password1 = cleaned.get('new_password1')
        password2 = cleaned.get('new_password2')
        if password1 and password2 and password1 != password2:
            self.add_error('new_password2', 'The two passwords do not match.')
        elif password1:
            password_validation.validate_password(password1)
        return cleaned


class UserDetailsForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'last_name': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'email': forms.EmailInput(attrs={'class': INPUT_CLASSES}),
        }

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        clash = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if clash.exists():
            raise forms.ValidationError('Another account already uses this email.')
        return email


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = [
            'phone', 'address_line1', 'address_line2', 'city',
            'state', 'postal_code', 'country', 'avatar', 'newsletter_opt_in',
        ]
        widgets = {
            'phone': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': '+91 98765 43210'}),
            'address_line1': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Street address'}),
            'address_line2': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Apartment, suite (optional)'}),
            'city': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'City'}),
            'state': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'State / Province'}),
            'postal_code': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Postal code'}),
            'country': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Country'}),
            'avatar': forms.ClearableFileInput(attrs={'class': 'text-sm text-stone-600'}),
        }
