"""سرویس‌های کاری سامانه: ساخت بازه‌های زمانی و رزرو/لغو نوبت."""

from datetime import datetime, timedelta

from django.db import transaction
from django.utils import timezone

from .models import Appointment, TimeSlot

# ساعات کاری پیشنهادی مطب: ۹ تا ۱۲ و ۱۵ تا ۱۸
DEFAULT_WORK_HOURS = (9, 10, 11, 15, 16, 17)
DEFAULT_DAYS_AHEAD = 14


def build_slots_for_doctor(doctor, days=DEFAULT_DAYS_AHEAD, hours=DEFAULT_WORK_HOURS):
    """ساخت بازه‌های زمانی آزاد برای پزشک در چند روز آینده.

    بازه‌های تکراری ساخته نمی‌شوند تا اجرای مجدد سرویس بی‌خطر باشد.
    """
    now = timezone.localtime()
    created = 0
    for day_offset in range(1, days + 1):
        day = (now + timedelta(days=day_offset)).date()
        for hour in hours:
            start = datetime(
                day.year,
                day.month,
                day.day,
                hour,
                0,
                tzinfo=timezone.get_current_timezone(),
            )
            end = start + timedelta(minutes=doctor.slot_duration)
            _, was_created = TimeSlot.objects.get_or_create(
                doctor=doctor,
                start_at=start,
                defaults={"end_at": end, "is_booked": False},
            )
            created += int(was_created)
    return created


class SlotUnavailable(Exception):
    """بازه انتخاب‌شده قابل رزرو نیست."""


@transaction.atomic
def reserve_slot(slot_id, patient):
    """رزرو اتمیک یک بازه زمانی برای بیمار.

    بازه با select_for_update قفل می‌شود و در صورت رزرو بودن، خطای
    SlotUnavailable برگردانده می‌شود تا دو بیمار یک بازه را نگیرند.
    """
    slot = (
        TimeSlot.objects.select_for_update()
        .select_related("doctor", "doctor__user")
        .get(pk=slot_id)
    )
    if slot.is_booked:
        raise SlotUnavailable("این بازه زمانی هم‌اکنون رزرو شده است.")
    if slot.start_at <= timezone.now():
        raise SlotUnavailable("زمان این بازه گذشته است.")
    slot.is_booked = True
    slot.save(update_fields=["is_booked"])
    return Appointment.objects.create(
        slot=slot,
        patient=patient,
        doctor=slot.doctor,
        status=Appointment.Status.CONFIRMED,
    )


@transaction.atomic
def cancel_appointment(appointment):
    """لغو نوبت آینده و آزاد کردن بازه زمانی آن."""
    if appointment.status != Appointment.Status.CONFIRMED:
        raise SlotUnavailable("این نوبت در وضعیت قابل لغو نیست.")
    if appointment.slot.start_at <= timezone.now():
        raise SlotUnavailable("نوبت‌های گذشته قابل لغو نیستند.")
    appointment.status = Appointment.Status.CANCELLED
    appointment.save(update_fields=["status", "updated_at"])
    slot = appointment.slot
    slot.is_booked = False
    slot.save(update_fields=["is_booked"])
    return appointment
