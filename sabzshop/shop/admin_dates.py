"""نمایش تاریخ شمسی در پنل مدیریت (لیست‌ها و فیلدهای فقط‌خواندنی).
فیلدهای ورودی (انتخاب تاریخ در فرم) همان میلادی می‌مانند."""
import datetime

from django.contrib.admin import helpers, utils
from django.contrib.admin.templatetags import admin_list
from django.db import models

from .jalali import jalali_numeric


def install():
    if getattr(utils, '_jalali_installed', False):
        return
    original_field = utils.display_for_field
    original_value = utils.display_for_value

    def display_for_field(value, field, empty_value_display, *args, **kwargs):
        if isinstance(value, datetime.date) and isinstance(field, models.DateField):
            return jalali_numeric(value, with_time=isinstance(value, datetime.datetime))
        return original_field(value, field, empty_value_display, *args, **kwargs)

    def display_for_value(value, empty_value_display, boolean=False, *args, **kwargs):
        if not boolean and isinstance(value, datetime.date):
            return jalali_numeric(value, with_time=isinstance(value, datetime.datetime))
        return original_value(value, empty_value_display, boolean, *args, **kwargs)

    for module in (utils, admin_list, helpers):
        if hasattr(module, 'display_for_field'):
            module.display_for_field = display_for_field
        if hasattr(module, 'display_for_value'):
            module.display_for_value = display_for_value
    utils._jalali_installed = True