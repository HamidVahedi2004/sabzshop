from django import template

from shop.models import Category

register = template.Library()

FA_DIGITS = str.maketrans('0123456789,', '۰۱۲۳۴۵۶۷۸۹٬')


@register.simple_tag
def nav_categories():
    return Category.objects.all()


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
