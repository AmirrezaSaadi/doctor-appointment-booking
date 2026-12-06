"""کمکی‌های نمایش تاریخ شمسی (مشترک بین ویوها و قالب‌ها)."""

import jdatetime
from django.utils import timezone

PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
MONTHS = [
    "فروردین",
    "اردیبهشت",
    "خرداد",
    "تیر",
    "مرداد",
    "شهریور",
    "مهر",
    "آبان",
    "آذر",
    "دی",
    "بهمن",
    "اسفند",
]
WEEKDAYS = ["شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه"]


def to_fa_digits(value):
    return str(value).translate(PERSIAN_DIGITS)


def localize(value):
    return timezone.localtime(value) if timezone.is_aware(value) else value


def jalali_date(value):
    return jdatetime.date.fromgregorian(date=localize(value).date())


def jdate(value):
    """۱۴۰۵/۰۹/۱۶"""
    return to_fa_digits(jalali_date(value).strftime("%Y/%m/%d"))


def jtime(value):
    """۱۵:۰۰"""
    return to_fa_digits(localize(value).strftime("%H:%M"))


def jdatetime_long(value):
    """سه‌شنبه ۱۷ آذر ۱۴۰۵ — ساعت ۰۹:۰۰"""
    if not value:
        return ""
    day = jalali_date(value)
    return (
        f"{WEEKDAYS[day.weekday()]} {to_fa_digits(day.day)} "
        f"{MONTHS[day.month - 1]} {to_fa_digits(day.year)} — "
        f"ساعت {to_fa_digits(localize(value).strftime('%H:%M'))}"
    )


def jweekday(value):
    return WEEKDAYS[jalali_date(value).weekday()]
