from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from craft1.forms import LongTextField

from .models import ModeratorMessage


class RegisterForm(UserCreationForm):
    email = forms.EmailField(
        label="Email",
        max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


class DeleteAccountForm(forms.Form):
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_password(self):
        password = self.cleaned_data["password"]
        if not self.user.check_password(password):
            raise forms.ValidationError("The password is not correct.")
        return password


class BanForm(forms.Form):
    reason = forms.CharField(
        label="Reason shown to the user",
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 3, "cols": 60}),
    )


class ModeratorMessageForm(forms.ModelForm):
    class Meta:
        model = ModeratorMessage
        fields = ["text"]
        field_classes = {"text": LongTextField}
        labels = {"text": "Your message to the moderators"}
        help_texts = {"text": f"Up to {ModeratorMessage.MAX_LENGTH} characters."}
        widgets = {"text": forms.Textarea(attrs={"rows": 6})}
