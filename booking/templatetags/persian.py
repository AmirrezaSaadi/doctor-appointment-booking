"""فیلترهای نمایش تاریخ شمسی و اعداد فارسی در قالب‌ها."""

from django import template

from booking.persian_utils import jdate as _jdate
from booking.persian_utils import jdatetime_long as _jdatetime_long
from booking.persian_utils import jtime as _jtime
from booking.persian_utils import jweekday as _jweekday
from booking.persian_utils import to_fa_digits

register = template.Library()


@register.filter
def fa_digits(value):
    return to_fa_digits(value)


@register.filter
def jdate(value):
    """نمایش تاریخ به شکل ۱۴۰۵/۰۹/۱۶"""
    return _jdate(value) if value else ""


@register.filter
def jtime(value):
    """نمایش ساعت به شکل ۱۵:۰۰"""
    return _jtime(value) if value else ""


@register.filter
def jdatetime_long(value):
    """نمایش کامل: سه‌شنبه ۱۷ آذر ۱۴۰۵ — ساعت ۰۹:۰۰"""
    return _jdatetime_long(value) if value else ""


@register.filter
def jweekday(value):
    return _jweekday(value) if value else ""
