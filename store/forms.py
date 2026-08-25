from django import forms

from .models import NewsletterSubscriber, Review

INPUT_CLASSES = (
    "w-full rounded-lg border border-stone-300 bg-white px-4 py-3 text-sm text-stone-800 "
    "placeholder-stone-400 transition focus:border-rose-500 focus:outline-none focus:ring-2 "
    "focus:ring-rose-500/30"
)


class ContactForm(forms.Form):
    """
    Enquiries are emailed straight to the shop owner and never written to the
    database, so this is a plain Form rather than a ModelForm.
    """

    name = forms.CharField(
        max_length=120,
        widget=forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Your name'}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'you@example.com'}),
    )
    subject = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'How can we help?'}),
    )
    message = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': INPUT_CLASSES, 'rows': 6, 'placeholder': 'Tell us a little more...',
        }),
    )

    # Bots fill every field they can see; humans never see this one.
    website = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'hidden', 'tabindex': '-1', 'autocomplete': 'off', 'aria-hidden': 'true',
        }),
    )

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()

    def clean_message(self):
        message = self.cleaned_data['message'].strip()
        if len(message) < 10:
            raise forms.ValidationError('Please give us a little more detail.')
        return message

    def clean_website(self):
        # A filled honeypot means a bot; fail quietly rather than explaining why.
        if self.cleaned_data.get('website'):
            raise forms.ValidationError('Could not send that message.')
        return ''


class NewsletterForm(forms.ModelForm):
    class Meta:
        model = NewsletterSubscriber
        fields = ['email']
        widgets = {
            'email': forms.EmailInput(attrs={'placeholder': 'Enter your email address'}),
        }

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()


class ReviewForm(forms.ModelForm):
    rating = forms.TypedChoiceField(
        choices=[(index, f"{index} star{'s' if index > 1 else ''}") for index in range(5, 0, -1)],
        coerce=int,
        initial=5,
        widget=forms.RadioSelect(attrs={'class': 'peer sr-only'}),
    )

    class Meta:
        model = Review
        fields = ['rating', 'title', 'comment']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': INPUT_CLASSES, 'placeholder': 'Sum up your experience',
            }),
            'comment': forms.Textarea(attrs={
                'class': INPUT_CLASSES, 'rows': 4,
                'placeholder': 'How did it fit? How does it feel to wear?',
            }),
        }
