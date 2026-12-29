from datetime import timedelta

from django.db import models
from django.utils import timezone
from shop.models import Product
from account.models import ShopUser
from cart.shipping import shipping_cost


class Order(models.Model):
    
    class Status(models.TextChoices):
        Pending_Review= 'PR', 'pending review'
        Order_Confirmed= 'oc', 'order confirmed'
        Recevied_From_Seller= 'RFS', 'received from seller'
        Preparing_Order= 'PO', 'preparing order'
        Deliverd_To_Postal_Service= 'DTPS', 'deliverd to postal service'
        Refunded_Due_To_Out_Of_Stock= 'RDTOOS', 'refunded due to out of stock'
        Canceled= 'CAN', 'canceled'
        Return_Requested= 'RR', 'return requested'
        Returned= 'RET', 'returned'
    
    buyer= models.ForeignKey(ShopUser, related_name="orders", on_delete=models.SET_NULL, null=True, blank=True)
    firstname= models.CharField(max_length=100)
    lastname= models.CharField(max_length=100)
    phone= models.CharField(max_length=11)
    address= models.CharField(max_length=255)
    postal_code= models.CharField(max_length=11)
    province= models.CharField(max_length=255)
    city= models.CharField(max_length=255)
    created= models.DateTimeField(auto_now_add=True)
    updated= models.DateTimeField(auto_now=True)
    paid= models.BooleanField(default=False)
    status= models.CharField(choices=Status.choices, default=Status.Pending_Review)
    tracking_code= models.CharField(max_length=40, blank=True, verbose_name='کد رهگیری پستی')
    coupon= models.ForeignKey('shop.Coupon', related_name='orders', on_delete=models.SET_NULL, null=True, blank=True, verbose_name='کد تخفیف')
    coupon_code= models.CharField(max_length=30, blank=True, verbose_name='کد تخفیف استفاده‌شده')
    discount= models.PositiveBigIntegerField(default=0, verbose_name='مبلغ تخفیف')
    shipped_at= models.DateTimeField(null=True, blank=True, verbose_name='زمان تحویل به پست')
    cancel_reason= models.CharField(max_length=200, blank=True, verbose_name='دلیل لغو')
    canceled_at= models.DateTimeField(null=True, blank=True, verbose_name='زمان لغو')
    return_reason= models.CharField(max_length=20, blank=True, verbose_name='دلیل مرجوعی')
    return_description= models.TextField(max_length=500, blank=True, verbose_name='توضیح مرجوعی')
    return_requested_at= models.DateTimeField(null=True, blank=True, verbose_name='زمان درخواست مرجوعی')
    
    
    class Meta:
        ordering= ['-created']
        indexes= [
            models.Index(fields=['-created']),
        ]
        
    CANCEL_REASONS= [
        ('mistake', 'اشتباهی سفارش دادم'),
        ('change', 'نظرم عوض شد'),
        ('price', 'قیمت مناسب‌تری پیدا کردم'),
        ('slow', 'ارسال دیر است'),
        ('other', 'سایر موارد'),
    ]
    RETURN_REASONS= [
        ('damaged', 'کالا آسیب‌دیده یا معیوب است'),
        ('wrong', 'کالای اشتباه ارسال شده'),
        ('size', 'سایز مناسب نیست'),
        ('other', 'سایر موارد'),
    ]
    RETURN_DAYS= 7  # مهلت درخواست مرجوعی بعد از تحویل به پست

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._orig_status= self.status

    def save(self, *args, **kwargs):
        # زمان تحویل به پست، اولین باری که وضعیت «تحویل پست شد» می‌شود ثبت می‌شود
        if self.status == self.Status.Deliverd_To_Postal_Service and self._orig_status != self.status and not self.shipped_at:
            self.shipped_at= timezone.now()
        super().save(*args, **kwargs)
        self._orig_status= self.status

    def get_return_reason_display_fa(self):
        return dict(self.RETURN_REASONS).get(self.return_reason, '')

    def can_cancel(self):
        # فقط قبل از آماده‌سازی
        return self.status in (self.Status.Pending_Review, self.Status.Order_Confirmed)

    def return_deadline(self):
        if self.shipped_at:
            return self.shipped_at + timedelta(days=self.RETURN_DAYS)
        return None

    def can_request_return(self):
        if not self.paid or self.status != self.Status.Deliverd_To_Postal_Service:
            return False
        deadline= self.return_deadline()
        return deadline is None or timezone.now() <= deadline

    def get_total_cost(self):
        return sum(item.get_cost() for item in self.items.all())
    
    
    def get_post_cost(self):
        weight= sum(item.get_weight() for item in self.items.all())
        return shipping_cost(weight, self.get_total_cost())


    STATUS_FA= {
        'PR': 'در انتظار بررسی',
        'oc': 'تأیید شد',
        'RFS': 'در حال آماده‌سازی',
        'PO': 'در حال آماده‌سازی',
        'DTPS': 'تحویل پست شد',
        'RDTOOS': 'مرجوع شد (نبود موجودی)',
        'CAN': 'لغو شد',
        'RR': 'درخواست مرجوعی',
        'RET': 'مرجوع شد',
    }
    STEP_ORDER= {'PR': 0, 'oc': 1, 'RFS': 2, 'PO': 2, 'DTPS': 3}
    STEP_TITLES= ['ثبت سفارش', 'تأیید شد', 'آماده‌سازی', 'تحویل پست']

    def get_status_fa(self):
        if not self.paid and self.status == 'PR':
            return 'در انتظار پرداخت'
        return self.STATUS_FA.get(self.status, self.status)

    def get_steps(self):
        """مرحله‌های نوار پیگیری؛ برای سفارش مرجوع‌شده خالی است"""
        if self.status not in self.STEP_ORDER:
            return []
        current= self.STEP_ORDER[self.status]
        return [{'title': title, 'done': i <= current} for i, title in enumerate(self.STEP_TITLES)]

    def get_finel_cost(self):
        price= self.get_total_cost() - self.discount + self.get_post_cost()
        return price
        
        
    def __str__(self):
        return f"order{self.id}"
    
    
                

class Orderitem(models.Model):
    order= models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product= models.ForeignKey(Product, on_delete=models.CASCADE, related_name="order_items")
    price= models.PositiveBigIntegerField(default=0)
    quantity= models.PositiveBigIntegerField(default=1)
    weight= models.PositiveBigIntegerField(default=0)
    size= models.CharField(max_length=20, blank=True, verbose_name='سایز')
    
    
    def get_cost(self):
        return self.price * self.quantity
    
    def get_weight(self):
        weight= self.weight * self.quantity
        return weight
    
    def __str__(self):
        return f"order item{self.id}"
    
    
    

class Transaction(models.Model):
    STATUS_CHOICES= (
        ('pending', 'pending'),
        ('success', 'success'),
        ('failed', 'failed')
    )
    order= models.ForeignKey(Order, related_name='transaction', on_delete=models.CASCADE)
    price= models.DecimalField(max_digits=12, decimal_places=2)  # تومان
    track_id= models.CharField(max_length=50, blank=True, db_index=True)  # کد رهگیری درگاه
    status= models.CharField(choices= STATUS_CHOICES, default='pending')
    buy_time= models.DateTimeField(auto_now_add=True)
    
    
    def __str__(self):
        return f'Transaction {self.id} -- {self.status}'