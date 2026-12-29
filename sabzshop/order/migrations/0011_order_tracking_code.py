from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("order", "0010_add_size_and_track_id"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="tracking_code",
            field=models.CharField(
                blank=True, max_length=40, verbose_name="کد رهگیری پستی"
            ),
        ),
    ]