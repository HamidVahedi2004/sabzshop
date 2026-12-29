from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("shop", "0003_product_weight"),
    ]

    operations = [
        migrations.AddField(
            model_name="product",
            name="gender",
            field=models.CharField(
                blank=True,
                choices=[
                    ("men", "مردانه"),
                    ("women", "زنانه"),
                    ("unisex", "مردانه و زنانه"),
                ],
                max_length=10,
                verbose_name="جنسیت",
            ),
        ),
    ]