from django.db import transaction
from django.db.models.signals import post_save, pre_save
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


@receiver(pre_save, sender=Product)
def remember_stock(sender, instance, **kwargs):
    # آیا کالا تا همین لحظه ناموجود بوده؟
    instance._was_out = bool(instance.pk) and not Product.objects.filter(pk=instance.pk).exclude(inventory=0).exists()


@receiver(post_save, sender=Product)
def notify_when_back(sender, instance, created, **kwargs):
    # از ناموجود به موجود: به منتظران پیامک بده (بعد از ثبت نهایی تغییر)
    if not created and instance.inventory > 0 and getattr(instance, '_was_out', False):
        from .stock import notify_restock
        transaction.on_commit(lambda: notify_restock(instance))