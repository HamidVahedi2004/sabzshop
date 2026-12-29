from django.conf import settings
from django.utils import timezone

from cart.common.kavenegar import send_sms

from .models import StockAlert

MAX_PER_RUN = 200  # حداکثر پیامک در هر بار موجود شدن کالا


def notify_restock(product):
    """به کاربرانی که منتظر این کالا بودند پیامک می‌دهد. اگر ارسال نشد، درخواست می‌ماند تا دفعه بعد"""
    if product.inventory <= 0:
        return 0
    base = getattr(settings, 'SITE_URL', '').rstrip('/')
    link = f' {base}{product.get_absolute_url()}' if base else ''
    sent = 0
    alerts = StockAlert.objects.filter(product=product, notified_at__isnull=True).select_related('user')[:MAX_PER_RUN]
    for alert in alerts:
        if send_sms(alert.user.phone, f'مدرن شاپ: «{product.name}» دوباره موجود شد.{link}'):
            StockAlert.objects.filter(pk=alert.pk).update(notified_at=timezone.now())
            sent += 1
    return sent