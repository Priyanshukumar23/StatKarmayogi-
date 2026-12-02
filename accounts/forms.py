from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from .models import User
from .validators import PasswordComplexityValidator


class RegistrationForm(UserCreationForm):

    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in ('password1', 'password2'):
            self.fields[field_name].widget.attrs.update({
                'minlength': '8',
                'maxlength': '16',
            })


class CustomLoginForm(AuthenticationForm):
    """Validate password complexity requirements on login as well."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password'].widget.attrs.update({
            'minlength': '8',
            'maxlength': '16',
        })

    def clean_password(self):
        password = self.cleaned_data.get('password', '')
        PasswordComplexityValidator().validate(password)
        return password