from django.apps import AppConfig


class ShopConfig(AppConfig):
    name = 'shop'

    def ready(self):
        import shop.signals
        from . import admin_dates
        admin_dates.install()  # تاریخ شمسی در پنل مدیریت