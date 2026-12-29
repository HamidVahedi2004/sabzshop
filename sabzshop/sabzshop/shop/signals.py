from django.db.models.signals import pre_save
from .models import *
from django.dispatch import receiver


def guess_gender(name, description):
    # اول نام محصول بررسی می‌شود، اگر چیزی نداشت توضیحات
    for text in (name, description):
        women = any(word in text for word in ('زنانه', 'دخترانه'))
        men = any(word in text for word in ('مردانه', 'پسرانه'))
        if women and men:
            return Product.Gender.UNISEX
        if women:
            return Product.Gender.WOMEN
        if men:
            return Product.Gender.MEN
    return ''


@receiver(pre_save, sender=Product)
def calculate_newprice(sender, instance, **kwargs):
    instance.new_price = instance.price - instance.off


@receiver(pre_save, sender=Product)
def set_gender(sender, instance, **kwargs):
    if not instance.gender:
        instance.gender = guess_gender(instance.name, instance.description)
