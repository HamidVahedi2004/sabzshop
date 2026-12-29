# جنسیت محصولات موجود را از روی نام و توضیحات پر می‌کند
from django.db import migrations


def guess_gender(name, description):
    for text in (name, description):
        women = any(word in text for word in ('زنانه', 'دخترانه'))
        men = any(word in text for word in ('مردانه', 'پسرانه'))
        if women and men:
            return 'unisex'
        if women:
            return 'women'
        if men:
            return 'men'
    return ''


def fill_gender(apps, schema_editor):
    Product = apps.get_model('shop', 'Product')
    for product in Product.objects.filter(gender=''):
        gender = guess_gender(product.name, product.description)
        if gender:
            Product.objects.filter(pk=product.pk).update(gender=gender)


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0004_add_gender'),
    ]

    operations = [
        migrations.RunPython(fill_gender, migrations.RunPython.noop),
    ]
