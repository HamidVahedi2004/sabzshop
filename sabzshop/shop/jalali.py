"""تبدیل تاریخ میلادی به شمسی و قالب‌بندی آن برای صفحه‌ها و پنل مدیریت.
تاریخ در دیتابیس همان میلادی (استاندارد) ذخیره می‌شود و فقط هنگام نمایش شمسی می‌شود."""
import datetime

from django.utils import timezone

JALALI_MONTHS = ['فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور',
                 'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند']

FA_DIGITS = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')


def to_jalali(gy, gm, gd):
    """تبدیل تاریخ میلادی به شمسی"""
    g_days = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = 355666 + 365 * gy + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400 + gd + g_days[gm - 1]
    jy = -1595 + 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm, jd = 1 + days // 31, 1 + days % 31
    else:
        jm, jd = 7 + (days - 186) // 30, 1 + (days - 186) % 30
    return jy, jm, jd


def localize(value):
    """زمان‌های aware به منطقه زمانی پروژه (تهران) می‌روند"""
    if isinstance(value, datetime.datetime) and timezone.is_aware(value):
        return timezone.localtime(value)
    return value


def jalali_parts(value):
    value = localize(value)
    jy, jm, jd = to_jalali(value.year, value.month, value.day)
    return value, jy, jm, jd


def jalali_text(value):
    """مثلاً ۲۵ آذر ۱۴۰۵ (با ارقام فارسی)"""
    if not value:
        return ''
    _, jy, jm, jd = jalali_parts(value)
    return f'{jd} {JALALI_MONTHS[jm - 1]} {jy}'.translate(FA_DIGITS)


def jalali_text_time(value):
    """مثلاً ۲۵ آذر ۱۴۰۵، ۱۴:۳۰ (برای تاریخ بدون ساعت فقط تاریخ)"""
    if not value:
        return ''
    local, _, _, _ = jalali_parts(value)
    text = jalali_text(value)
    if isinstance(local, datetime.datetime):
        text += '، ' + local.strftime('%H:%M').translate(FA_DIGITS)
    return text


def jalali_numeric(value, with_time=False):
    """مثلاً 1405/09/25 یا 1405/09/25 14:30 (ارقام انگلیسی؛ برای جدول‌ها و فایل اکسل)"""
    if not value:
        return ''
    local, jy, jm, jd = jalali_parts(value)
    text = f'{jy}/{jm:02d}/{jd:02d}'
    if with_time and isinstance(local, datetime.datetime):
        text += ' ' + local.strftime('%H:%M')
    return text