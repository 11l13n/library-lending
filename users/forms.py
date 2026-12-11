from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


class SignUpForm(UserCreationForm):
    email = forms.EmailField(label="Электронная почта")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "display_name", "email")

    def clean_display_name(self):
        name = self.cleaned_data["display_name"]
        if name and not name.isprintable():
            raise forms.ValidationError("Имя содержит недопустимые символы.")
        return name


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("display_name", "email")

    clean_display_name = SignUpForm.clean_display_name
