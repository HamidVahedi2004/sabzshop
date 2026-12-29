# رمز مشترک «123456» (و رمزهای هش‌نشده) را از حساب کاربران عادی برمی‌دارد.
# این کاربران از این به بعد با کد پیامکی وارد می‌شوند. حساب مدیرها تغییر نمی‌کند.
from django.contrib.auth.hashers import check_password, identify_hasher, make_password
from django.db import migrations


def remove_default_passwords(apps, schema_editor):
    ShopUser = apps.get_model('account', 'ShopUser')
    for user in ShopUser.objects.filter(is_staff=False, is_superuser=False):
        try:
            identify_hasher(user.password)
            weak = check_password('123456', user.password)
        except ValueError:
            weak = not user.password.startswith('!')  # رمز خام ذخیره شده
        if weak:
            user.password = make_password(None)
            user.save(update_fields=['password'])


class Migration(migrations.Migration):

    dependencies = [
        ('account', '0003_optional_profile_fields'),
    ]

    operations = [
        migrations.RunPython(remove_default_passwords, migrations.RunPython.noop),
    ]
