import re
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _


class PasswordComplexityValidator:
    """Enforce length (8-16), uppercase, numeric, and special character rules."""

    def __init__(self, min_length=8, max_length=16):
        self.min_length = min_length
        self.max_length = max_length

    def validate(self, password, user=None):
        errors = []

        if len(password) < self.min_length:
            errors.append(
                _(f'Password must be at least {self.min_length} characters long.')
            )

        if len(password) > self.max_length:
            errors.append(
                _(f'Password must not exceed {self.max_length} characters.')
            )

        if not re.search(r'[A-Z]', password):
            errors.append(
                _('Password must contain at least one uppercase letter (A-Z).')
            )

        if not re.search(r'[0-9]', password):
            errors.append(
                _('Password must contain at least one number (0-9).')
            )

        if not re.search(r'[^A-Za-z0-9\s]', password):
            errors.append(
                _('Password must contain at least one special character (e.g. !@#$%^&*).')
            )

        if errors:
            raise ValidationError(errors)

    def get_help_text(self):
        return _(
            f'Your password must be {self.min_length}-{self.max_length} characters long '
            'and include at least one uppercase letter, one number, and one special character.'
        )
