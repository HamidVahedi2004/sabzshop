from django.db.models.signals import pre_save
from django.dispatch import receiver

from cart.common.kavenegar import send_sms

from .models import Order

STATUS_FA = {
    Order.Status.Pending_Review: 'در انتظار بررسی',
    Order.Status.Order_Confirmed: 'تأیید شد',
    Order.Status.Recevied_From_Seller: 'از فروشنده دریافت شد',
    Order.Status.Preparing_Order: 'در حال آماده‌سازی',
    Order.Status.Deliverd_To_Postal_Service: 'تحویل پست شد',
    Order.Status.Refunded_Due_To_Out_Of_Stock: 'به دلیل نبود موجودی مرجوع شد',
}


@receiver(pre_save, sender=Order)
def status_change(sender, instance, **kwargs):
    old = Order.objects.filter(pk=instance.pk).first() if instance.pk else None
    if old and old.status != instance.status:
        status = STATUS_FA.get(instance.status, instance.status)
        # پیامک به شماره گیرنده همان سفارش
        send_sms(instance.phone, f'وضعیت سفارش {instance.id}: {status}')
