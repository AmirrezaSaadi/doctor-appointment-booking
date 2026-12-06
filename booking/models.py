"""مدل‌های داده سامانه نوبت‌دهی پزشک."""

from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models


class User(AbstractUser):
    """کاربر سامانه؛ هر کاربر در نقش بیمار یا پزشک ثبت‌نام می‌کند."""

    class Role(models.TextChoices):
        PATIENT = "patient", "بیمار"
        DOCTOR = "doctor", "پزشک"

    phone_validator = RegexValidator(
        regex=r"^09\d{9}$",
        message="شماره تماس باید با ۰۹ شروع شود و ۱۱ رقم باشد.",
    )

    full_name = models.CharField("نام و نام خانوادگی", max_length=120, blank=True)
    email = models.EmailField("ایمیل", unique=True)
    role = models.CharField(
        "نقش کاربر", max_length=10, choices=Role.choices, default=Role.PATIENT
    )
    phone = models.CharField(
        "شماره تماس", max_length=11, blank=True, validators=[phone_validator]
    )

    REQUIRED_FIELDS = ["email"]

    class Meta:
        verbose_name = "کاربر"
        verbose_name_plural = "کاربران"

    def __str__(self):
        return self.full_name or self.get_username()

    @property
    def is_patient(self):
        return self.role == self.Role.PATIENT

    @property
    def is_doctor(self):
        return self.role == self.Role.DOCTOR


class Specialty(models.Model):
    """تخصص پزشکی، برای دسته‌بندی و جست‌وجوی پزشکان."""

    title = models.CharField("نام تخصص", max_length=80, unique=True)

    class Meta:
        verbose_name = "تخصص"
        verbose_name_plural = "تخصص‌ها"
        ordering = ["title"]

    def __str__(self):
        return self.title


class DoctorProfile(models.Model):
    """اطلاعات حرفه‌ای پزشک، متصل به حساب کاربری او."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="doctor_profile",
        limit_choices_to={"role": User.Role.DOCTOR},
        verbose_name="کاربر پزشک",
    )
    specialty = models.ForeignKey(
        Specialty,
        on_delete=models.PROTECT,
        related_name="doctors",
        verbose_name="تخصص",
    )
    license_number = models.CharField("شماره پروانه", max_length=20, blank=True)
    bio = models.TextField("معرفی کوتاه", blank=True)
    visit_fee = models.PositiveIntegerField("هزینه ویزیت (تومان)", default=0)
    slot_duration = models.PositiveSmallIntegerField(
        "مدت هر نوبت (دقیقه)", default=30
    )

    class Meta:
        verbose_name = "پزشک"
        verbose_name_plural = "پزشکان"
        ordering = ["user__full_name"]

    def __str__(self):
        return f"دکتر {self.user} — {self.specialty}"


class TimeSlot(models.Model):
    """بازه زمانی قابل رزرو در برنامه کاری پزشک."""

    doctor = models.ForeignKey(
        DoctorProfile,
        on_delete=models.CASCADE,
        related_name="slots",
        verbose_name="پزشک",
    )
    start_at = models.DateTimeField("شروع")
    end_at = models.DateTimeField("پایان")
    is_booked = models.BooleanField("رزرو شده", default=False)

    class Meta:
        verbose_name = "بازه زمانی"
        verbose_name_plural = "بازه‌های زمانی"
        ordering = ["start_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["doctor", "start_at"], name="unique_slot_per_doctor"
            )
        ]

    def __str__(self):
        return f"{self.doctor} | {self.start_at:%Y-%m-%d %H:%M}"


class Appointment(models.Model):
    """نوبت رزرو‌شده توسط بیمار."""

    class Status(models.TextChoices):
        CONFIRMED = "confirmed", "تأییدشده"
        CANCELLED = "cancelled", "لغو‌شده"
        DONE = "done", "انجام‌شده"

    # کلید یکتا روی slot تضمین می‌کند یک بازه زمانی به دو نوبت داده نشود.
    slot = models.OneToOneField(
        TimeSlot,
        on_delete=models.CASCADE,
        related_name="appointment",
        verbose_name="بازه زمانی",
    )
    patient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="appointments",
        limit_choices_to={"role": User.Role.PATIENT},
        verbose_name="بیمار",
    )
    doctor = models.ForeignKey(
        DoctorProfile,
        on_delete=models.CASCADE,
        related_name="appointments",
        verbose_name="پزشک",
    )
    status = models.CharField(
        "وضعیت", max_length=10, choices=Status.choices, default=Status.CONFIRMED
    )
    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین تغییر", auto_now=True)

    class Meta:
        verbose_name = "نوبت"
        verbose_name_plural = "نوبت‌ها"
        ordering = ["slot__start_at"]

    def __str__(self):
        return f"{self.patient} → {self.doctor} | {self.slot.start_at:%Y-%m-%d %H:%M}"

    @property
    def is_active(self):
        return self.status == self.Status.CONFIRMED
