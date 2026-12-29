from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils import timezone
# Create your models here.


class ShopUserManager(BaseUserManager):
    def create_user(self, phone, password=None, **extra_fields):
        if not phone:
            raise ValueError('You must provide phone number')
        user= self.model(phone=phone, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, phone, password=None, **extra_fields):
        extra_fields.setdefault('is_staff',True)
        extra_fields.setdefault('is_superuser',True)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError("is staff is not true")
        
        if extra_fields.get('is_superuser') is not True:
            raise ValueError("is superuser is not true")
        
        return self.create_user(phone, password, **extra_fields)
    
    
class ShopUser(AbstractBaseUser, PermissionsMixin):
    phone= models.CharField(max_length=11, unique=True)
    first_name= models.CharField(max_length=25, blank=True)
    last_name= models.CharField(max_length=25, blank=True)
    address= models.TextField(blank=True)
    is_staff= models.BooleanField(default=False)
    is_active= models.BooleanField(default=True)
    date_join= models.DateTimeField(default=timezone.now)
    
    objects= ShopUserManager()
    USERNAME_FIELD= 'phone'
    REQUIRED_FIELDS= []
    
    def __str__(self):
        return self.phone


class Address(models.Model):
    """آدرس ذخیره‌شده؛ هر کاربر چند آدرس دارد و یکی از آن‌ها پیش‌فرض است"""
    MAX_PER_USER= 5

    user= models.ForeignKey(ShopUser, related_name='addresses', on_delete=models.CASCADE)
    title= models.CharField(max_length=30, verbose_name='عنوان')
    firstname= models.CharField(max_length=100, verbose_name='نام')
    lastname= models.CharField(max_length=100, verbose_name='نام خانوادگی')
    phone= models.CharField(max_length=11, verbose_name='شماره موبایل')
    province= models.CharField(max_length=100, verbose_name='استان')
    city= models.CharField(max_length=100, verbose_name='شهر')
    address= models.CharField(max_length=255, verbose_name='نشانی')
    postal_code= models.CharField(max_length=11, verbose_name='کد پستی')
    is_default= models.BooleanField(default=False, verbose_name='آدرس پیش‌فرض')
    created= models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering= ['-is_default', '-created']
        verbose_name= 'آدرس'
        verbose_name_plural= 'آدرس‌ها'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.is_default:
            # فقط یک آدرس پیش‌فرض
            Address.objects.filter(user=self.user, is_default=True).exclude(pk=self.pk).update(is_default=False)

    def as_dict(self):
        return {
            'id': self.id, 'title': self.title,
            'firstname': self.firstname, 'lastname': self.lastname, 'phone': self.phone,
            'province': self.province, 'city': self.city,
            'address': self.address, 'postal_code': self.postal_code,
        }

    def __str__(self):
        return f'{self.title} - {self.user.phone}'