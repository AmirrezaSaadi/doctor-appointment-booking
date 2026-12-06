"""اعتبارسنج‌های اختصاصی با پیام‌های فارسی."""

from django.contrib.auth.password_validation import MinimumLengthValidator
from django.core.exceptions import ValidationError


class PersianMinimumLengthValidator(MinimumLengthValidator):
    """حداقل طول رمز عبور با پیام فارسی (پیام پیش‌فرض Django ترجمه فارسی ندارد)."""

    def validate(self, password, user=None):
        if len(password) < self.min_length:
            raise ValidationError(
                f"رمز عبور باید حداقل ۸ کاراکتر باشد.",
                code="password_too_short",
            )

    def get_help_text(self):
        return "رمز عبور باید حداقل ۸ کاراکتر باشد."
