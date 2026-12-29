from .models import Address, ShopUser
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django import forms


def check_phone(form):
    phone = form.cleaned_data.get('phone')

    if ShopUser.objects.filter(phone=phone).exclude(pk=form.instance.pk).exists():
        raise forms.ValidationError("phone already exists")
    if not phone.isdigit():
        raise forms.ValidationError('phone must be number')
    if not phone.startswith('09'):
        raise forms.ValidationError("phone must start with 09")
    if len(phone) != 11:
        raise forms.ValidationError("phone number must be 11 character")
    return phone


class ShopUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model= ShopUser
        fields=('phone', 'first_name', 'last_name', 'address', 'is_staff', 'is_active', 'date_join')

    def clean_phone(self):
        return check_phone(self)


class ShopUserChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model= ShopUser
        fields=('phone', 'first_name', 'last_name', 'address', 'is_staff', 'is_active', 'date_join')

    def clean_phone(self):
        return check_phone(self)


class ProfileForm(forms.ModelForm):
    """ویرایش مشخصات توسط خود کاربر"""
    class Meta:
        model= ShopUser
        fields=('first_name', 'last_name', 'address')
        labels={'first_name': 'نام', 'last_name': 'نام خانوادگی', 'address': 'نشانی پیش‌فرض'}
        widgets={'address': forms.Textarea(attrs={'rows': 3})}


# ارقام فارسی و عربی به انگلیسی تبدیل می‌شوند
DIGITS= str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


class AddressForm(forms.ModelForm):
    class Meta:
        model= Address
        fields=('title', 'firstname', 'lastname', 'phone', 'province', 'city', 'address', 'postal_code', 'is_default')
        labels={
            'title': 'عنوان آدرس (مثلاً خانه)', 'firstname': 'نام گیرنده', 'lastname': 'نام خانوادگی گیرنده',
            'phone': 'شماره موبایل', 'province': 'استان', 'city': 'شهر', 'address': 'نشانی',
            'postal_code': 'کد پستی', 'is_default': 'این آدرس پیش‌فرض باشد',
        }
        widgets={'address': forms.Textarea(attrs={'rows': 3})}

    def clean_phone(self):
        phone= self.cleaned_data['phone'].strip().translate(DIGITS)
        if not (phone.isdigit() and len(phone) == 11 and phone.startswith('09')):
            raise forms.ValidationError('شماره موبایل باید ۱۱ رقم و با ۰۹ شروع شود.')
        return phone

    def clean_postal_code(self):
        code= self.cleaned_data['postal_code'].strip().translate(DIGITS)
        if not (code.isdigit() and len(code) == 10):
            raise forms.ValidationError('کد پستی باید ۱۰ رقم باشد.')
        return code