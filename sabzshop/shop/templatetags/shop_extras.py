from django import template

from shop.models import Category, Wishlist
from shop.jalali import jalali_numeric, jalali_text, jalali_text_time
from shop.site_info import SITE_INFO

register = template.Library()

FA_DIGITS = str.maketrans('0123456789,', '۰۱۲۳۴۵۶۷۸۹٬')


@register.simple_tag
def nav_categories():
    return Category.objects.all()


@register.simple_tag
def site_info():
    return SITE_INFO


@register.filter
def fa_number(value):
    return str(value).translate(FA_DIGITS)


@register.filter
def toman(value):
    try:
        return f'{int(value):,}'.translate(FA_DIGITS)
    except (TypeError, ValueError):
        return ''


@register.filter
def off_percent(product):
    if not product.price or not product.off:
        return 0
    return round(product.off * 100 / product.price)


@register.simple_tag(takes_context=True)
def in_wishlist(context, product_id):
    """آیا این محصول در علاقه‌مندی‌های کاربر فعلی است؟ (یک کوئری برای هر درخواست)"""
    request = context.get('request')
    if request is None or not request.user.is_authenticated:
        return False
    ids = getattr(request, '_wishlist_ids', None)
    if ids is None:
        ids = set(Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True))
        request._wishlist_ids = ids
    return product_id in ids


@register.filter
def stars_percent(value):
    """عرض ستاره‌های پر (۰ تا ۱۰۰) برای میانگین امتیاز"""
    try:
        return round(float(value) * 20)
    except (TypeError, ValueError):
        return 0


@register.filter
def rating_fa(value):
    try:
        return f'{float(value):.1f}'.replace('.', '٫').translate(FA_DIGITS)
    except (TypeError, ValueError):
        return ''


@register.filter
def reviewer_name(user):
    """نام کاربر برای دیدگاه؛ اگر نام نداشت، شماره با بخشی پنهان"""
    name = f'{user.first_name} {user.last_name}'.strip()
    if name:
        return name
    return f'{user.phone[:4]}***{user.phone[-3:]}'.translate(FA_DIGITS)


@register.filter
def jdate(value):
    """تاریخ شمسی، مثلاً ۲۵ آذر ۱۴۰۵"""
    return jalali_text(value)


@register.filter
def jdatetime(value):
    """تاریخ و ساعت شمسی، مثلاً ۲۵ آذر ۱۴۰۵، ۱۴:۳۰"""
    return jalali_text_time(value)


@register.filter
def jnum(value):
    """تاریخ عددی شمسی، مثلاً ۱۴۰۵/۰۹/۲۵"""
    return jalali_numeric(value).translate(FA_DIGITS)


@register.filter
def jshort(value):
    """ماه و روز شمسی، مثلاً ۰۹/۲۵"""
    return jalali_numeric(value)[5:].translate(FA_DIGITS)