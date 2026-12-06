"""فرم‌های سامانه به همراه اعتبارسنجی ورودی‌ها."""

import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import DoctorProfile, Specialty, User


class RegisterForm(UserCreationForm):
    """ثبت‌نام بیمار یا پزشک؛ برای پزشک، پروفایل و بازه‌های زمانی ساخته می‌شود."""

    error_messages = {
        **UserCreationForm.error_messages,
        "password_mismatch": "دو رمز عبور وارد‌شده یکسان نیستند.",
    }

    full_name = forms.CharField(
        label="نام و نام خانوادگی", max_length=120, widget=forms.TextInput
    )
    email = forms.EmailField(label="ایمیل", widget=forms.EmailInput)
    phone = forms.CharField(
        label="شماره تماس (اختیاری)", max_length=11, required=False
    )
    role = forms.ChoiceField(
        label="نقش من",
        choices=User.Role.choices,
        initial=User.Role.PATIENT,
        widget=forms.RadioSelect,
    )
    specialty = forms.ModelChoiceField(
        label="تخصص (فقط برای پزشکان)",
        queryset=Specialty.objects.all(),
        required=False,
        empty_label="یک تخصص انتخاب کنید",
    )

    class Meta:
        model = User
        fields = ("full_name", "email", "phone", "role")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].label = "رمز عبور"
        self.fields["password2"].label = "تکرار رمز عبور"
        for name, field in self.fields.items():
            css = "radio" if isinstance(field.widget, forms.RadioSelect) else "input"
            field.widget.attrs.setdefault("class", css)
            field.widget.attrs.setdefault("autocomplete", "off")

    def clean_full_name(self):
        value = self.cleaned_data["full_name"].strip()
        # عنوان «دکتر» در نمایش اضافه می‌شود؛ برای جلوگیری از تکرار آن را حذف می‌کنیم.
        value = re.sub(r"^(دکتر|دكتر|Dr\.?)\s+", "", value, flags=re.IGNORECASE).strip()
        if len(value.split()) < 2:
            raise forms.ValidationError("نام و نام خانوادگی را کامل وارد کنید.")
        return value

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("این ایمیل قبلاً در سامانه ثبت شده است.")
        return email

    def clean_phone(self):
        phone = (self.cleaned_data.get("phone") or "").strip()
        if phone and not re.fullmatch(r"09\d{9}", phone):
            raise forms.ValidationError("شماره تماس باید ۱۱ رقم و با ۰۹ شروع شود.")
        return phone

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("role") == User.Role.DOCTOR and not cleaned.get("specialty"):
            self.add_error("specialty", "برای ثبت‌نام پزشک، انتخاب تخصص الزامی است.")
        return cleaned

    def _unique_username(self, email):
        base = re.sub(r"[^a-zA-Z0-9._-]", "", email.split("@")[0]) or "user"
        username = base
        counter = 1
        while User.objects.filter(username__iexact=username).exists():
            counter += 1
            username = f"{base}{counter}"
        return username

    def save(self, commit=True):
        user = super().save(commit=False)
        role = self.cleaned_data["role"]
        user.username = self._unique_username(self.cleaned_data["email"])
        user.email = self.cleaned_data["email"]
        user.full_name = self.cleaned_data["full_name"]
        user.phone = self.cleaned_data.get("phone", "")
        user.role = role
        if commit:
            user.save()
            if role == User.Role.DOCTOR:
                profile = DoctorProfile.objects.create(
                    user=user, specialty=self.cleaned_data["specialty"]
                )
                # اجرای سرویس ساخت بازه‌های زمانی در فرم نتیجه را کند نمی‌کند؛
                # این کار در ویو پس از ذخیره انجام می‌شود.
                self.created_doctor_profile = profile
            else:
                self.created_doctor_profile = None
        return user


class EmailAuthenticationForm(AuthenticationForm):
    """ورود با ایمیل یا نام کاربری."""

    username = forms.CharField(label="ایمیل یا نام کاربری")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password"].label = "رمز عبور"
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "input")
        self.error_messages["invalid_login"] = (
            "ایمیل/نام کاربری یا رمز عبور اشتباه است."
        )

    def clean_username(self):
        value = self.cleaned_data["username"].strip()
        if "@" in value:
            match = User.objects.filter(email__iexact=value).first()
            if match:
                return match.username
        return value


class DoctorSearchForm(forms.Form):
    """جست‌وجو و فیلتر فهرست پزشکان."""

    q = forms.CharField(
        label="جست‌وجو",
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "نام پزشک یا تخصص"}),
    )
    specialty = forms.ModelChoiceField(
        label="تخصص",
        queryset=Specialty.objects.all(),
        required=False,
        empty_label="همه تخصص‌ها",
    )
