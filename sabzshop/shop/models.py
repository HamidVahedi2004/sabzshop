import re

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

# Create your models here.
class Category(models.Model):
    name= models.CharField(max_length=255, verbose_name='نام دسته بندی')
    slug = models.SlugField(max_length=255, unique=True)

    class Meta:
        ordering= ['-name']
        indexes= [
            models.Index(fields=['name']),
           
        ]
        verbose_name ="دسته بندی"
        verbose_name_plural = " دسته بندی ها"
        
    def __str__(self):
        return self.name
    
    def get_absolute_url(self):
        return reverse('shop:product_list_by_category', args=[self.slug])
    


class Product(models.Model):
    class Gender(models.TextChoices):
        MEN = 'men', 'مردانه'
        WOMEN = 'women', 'زنانه'
        UNISEX = 'unisex', 'مردانه و زنانه'

    category= models.ForeignKey(Category, on_delete=models.CASCADE,related_name='products', verbose_name='دسته بندی')
    name= models.CharField(max_length=100, verbose_name='نام')
    slug= models.SlugField(max_length=255, unique=True, verbose_name='اسلاگ')
    description= models.TextField(max_length=1200, verbose_name='توضیحات')
    inventory= models.PositiveIntegerField(verbose_name="موجودی")
    weight= models.PositiveIntegerField(default=0, verbose_name='وزن')
    price= models.PositiveIntegerField(verbose_name='قیمت')
    off= models.PositiveIntegerField(default=0,verbose_name='تخفیف')
    new_price= models.PositiveIntegerField(default=0,verbose_name='قیمت ئس از تخفیف')
    created= models.DateTimeField(auto_now_add=True, verbose_name='زمان ایحاد')
    updated= models.DateTimeField(auto_now=True, verbose_name='زمان بروزرسانی')
    gender= models.CharField(max_length=10, choices=Gender.choices, blank=True, verbose_name='جنسیت')
    
    
    class Meta:
        ordering= ['-created']
        indexes= [
            models.Index(fields=['id', 'slug']),
            models.Index(fields=['name']),
            models.Index(fields=['-created']),
        ]
        verbose_name ="محصول"
        verbose_name_plural = " محصولات"
        
    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("shop:product_detail", args=[self.id, self.slug])

    @property
    def sizes(self):
        """سایزها از ویژگی «سایز» خوانده می‌شوند، مثلا 37_38_39 یا XL-XXL"""
        result = []
        for feature in self.feature.all():
            if feature.name.strip() == 'سایز':
                for size in re.split(r'[_\-,،/\s]+', feature.value):
                    if size and size not in result:
                        result.append(size)
        return result
    


class Image(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images', verbose_name="محصول")
    title = models.CharField(verbose_name="موضوع")
    image_field= models.ImageField(upload_to="image_of_product/", height_field=None, width_field=None, max_length=None)
    description = models.TextField(verbose_name="توضیحات")
    created = models.DateTimeField(verbose_name="ساخت", auto_now_add=True)
    
    class Meta:
        ordering = ['-created']
        indexes = [
            models.Index(fields= ['-created'])
        ]
        verbose_name = "عکس"
        verbose_name_plural = "عکس ها"
    
    def __str__(self):
        return self.title


    
class Productfeature(models.Model):
    name= models.CharField(max_length=255, verbose_name='نام')
    value= models.CharField(max_length=255, verbose_name='مثدار ویژگی')
    product= models.ForeignKey(Product, on_delete=models.CASCADE, related_name='feature', verbose_name='ویژگی ها')
    
    def __str__(self):
        return self.name + ":" + self.value


class Review(models.Model):
    """دیدگاه و امتیاز کاربر برای یک محصول (هر کاربر یک دیدگاه برای هر محصول)"""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews', verbose_name='محصول')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reviews', verbose_name='کاربر')
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], verbose_name='امتیاز')
    recommend = models.BooleanField(default=True, verbose_name='خرید این کالا را پیشنهاد می‌کنم')
    text = models.TextField(max_length=1000, blank=True, verbose_name='متن دیدگاه')
    approved = models.BooleanField(default=True, verbose_name='نمایش داده شود')
    created = models.DateTimeField(auto_now_add=True, verbose_name='زمان ثبت')
    updated = models.DateTimeField(auto_now=True, verbose_name='زمان ویرایش')

    class Meta:
        ordering = ['-created']
        constraints = [
            models.UniqueConstraint(fields=['product', 'user'], name='one_review_per_user_product'),
        ]
        verbose_name = 'دیدگاه'
        verbose_name_plural = 'دیدگاه‌ها'

    def __str__(self):
        return f'{self.product} - {self.rating}'


class Wishlist(models.Model):
    """لیست علاقه‌مندی‌های کاربر"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='wishlist', verbose_name='کاربر')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='wishlists', verbose_name='محصول')
    created = models.DateTimeField(auto_now_add=True, verbose_name='زمان افزودن')

    class Meta:
        ordering = ['-created']
        constraints = [
            models.UniqueConstraint(fields=['user', 'product'], name='one_wishlist_item_per_user_product'),
        ]
        verbose_name = 'علاقه‌مندی'
        verbose_name_plural = 'علاقه‌مندی‌ها'

    def __str__(self):
        return f'{self.user} - {self.product}'


FA_DIGITS = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')


def normalize_code(code):
    """کد تخفیف را تمیز می‌کند: فاصله‌ها، حروف بزرگ و ارقام فارسی"""
    fa = str.maketrans('۰۱۲۳۴۵۶۷۸۹', '0123456789')
    return str(code).strip().translate(fa).upper()


class Coupon(models.Model):
    """کد تخفیف (درصدی یا مبلغ ثابت)"""
    class Kind(models.TextChoices):
        PERCENT = 'percent', 'درصدی'
        FIXED = 'fixed', 'مبلغ ثابت (تومان)'

    code = models.CharField(max_length=30, unique=True, verbose_name='کد')
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.PERCENT, verbose_name='نوع تخفیف')
    value = models.PositiveIntegerField(verbose_name='مقدار', help_text='درصد (۱ تا ۱۰۰) یا مبلغ به تومان')
    max_discount = models.PositiveIntegerField(default=0, verbose_name='سقف تخفیف (تومان)', help_text='فقط برای تخفیف درصدی؛ ۰ یعنی بدون سقف')
    min_order = models.PositiveIntegerField(default=0, verbose_name='حداقل خرید (تومان)')
    usage_limit = models.PositiveIntegerField(default=0, verbose_name='تعداد دفعات قابل استفاده', help_text='۰ یعنی نامحدود')
    used_count = models.PositiveIntegerField(default=0, verbose_name='تعداد استفاده‌شده')
    expires = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ انقضا')
    active = models.BooleanField(default=True, verbose_name='فعال')
    created = models.DateTimeField(auto_now_add=True, verbose_name='زمان ساخت')

    class Meta:
        ordering = ['-created']
        verbose_name = 'کد تخفیف'
        verbose_name_plural = 'کدهای تخفیف'

    def __str__(self):
        return self.code

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.kind == self.Kind.PERCENT and not 1 <= self.value <= 100:
            raise ValidationError({'value': 'برای تخفیف درصدی عددی بین ۱ تا ۱۰۰ وارد کنید.'})

    def save(self, *args, **kwargs):
        self.code = normalize_code(self.code)
        super().save(*args, **kwargs)

    def validate_for(self, goods_total, user=None):
        """اگر کد قابل استفاده نباشد، متن خطا را برمی‌گرداند؛ وگرنه رشته خالی"""
        if not self.active:
            return 'این کد تخفیف معتبر نیست.'
        if self.expires and self.expires < timezone.now():
            return 'این کد تخفیف منقضی شده است.'
        if self.usage_limit and self.used_count >= self.usage_limit:
            return 'ظرفیت استفاده از این کد تمام شده است.'
        if goods_total < self.min_order:
            return f'این کد برای خرید حداقل {self.min_order:,} تومان است.'.translate(FA_DIGITS)
        # هر کاربر فقط یک بار (سفارش پرداخت‌شده)
        if user is not None and user.is_authenticated and self.orders.filter(buyer=user, paid=True).exclude(status__in=['CAN', 'RET']).exists():
            return 'شما قبلاً از این کد استفاده کرده‌اید.'
        return ''

    def discount_for(self, goods_total):
        if self.kind == self.Kind.PERCENT:
            discount = goods_total * self.value // 100
            if self.max_discount:
                discount = min(discount, self.max_discount)
        else:
            discount = self.value
        return max(0, min(discount, goods_total))


class StockAlert(models.Model):
    """درخواست «وقتی موجود شد خبرم کن» برای کالای ناموجود؛ اعلان با پیامک به شماره کاربر می‌رود"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='stock_alerts', verbose_name='کاربر')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='stock_alerts', verbose_name='محصول')
    created = models.DateTimeField(auto_now_add=True, verbose_name='زمان درخواست')
    notified_at = models.DateTimeField(null=True, blank=True, verbose_name='زمان ارسال پیامک')

    class Meta:
        ordering = ['-created']
        constraints = [
            models.UniqueConstraint(fields=['user', 'product'], name='one_stock_alert_per_user_product'),
        ]
        verbose_name = 'اعلان موجودی'
        verbose_name_plural = 'اعلان‌های موجودی'

    def __str__(self):
        return f'{self.user} - {self.product}'
    
    



class Question(models.Model):
    """پرسش کاربر درباره یک محصول؛ بعد از تأیید مدیر نمایش داده می‌شود"""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='questions', verbose_name='محصول')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='questions', verbose_name='کاربر')
    text = models.TextField(max_length=300, verbose_name='متن پرسش')
    approved = models.BooleanField(default=False, verbose_name='تأیید شده')
    created = models.DateTimeField(auto_now_add=True, verbose_name='زمان ثبت')

    class Meta:
        ordering = ['-created']
        verbose_name = 'پرسش'
        verbose_name_plural = 'پرسش‌ها'

    def __str__(self):
        return self.text[:40]


class Answer(models.Model):
    """پاسخ به یک پرسش؛ پاسخ مدیر (کاربر staff) همان لحظه نمایش داده می‌شود، پاسخ بقیه بعد از تأیید"""
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='answers', verbose_name='پرسش')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='answers', verbose_name='کاربر')
    text = models.TextField(max_length=500, verbose_name='متن پاسخ')
    approved = models.BooleanField(default=False, verbose_name='تأیید شده')
    created = models.DateTimeField(auto_now_add=True, verbose_name='زمان ثبت')

    class Meta:
        ordering = ['created']
        verbose_name = 'پاسخ'
        verbose_name_plural = 'پاسخ‌ها'

    @property
    def is_official(self):
        return self.user.is_staff

    def __str__(self):
        return self.text[:40]