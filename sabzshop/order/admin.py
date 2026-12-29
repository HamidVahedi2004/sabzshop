from django.contrib import admin
from .models import *
import openpyxl
from django.http import HttpResponse
from django.urls import reverse
from django.utils.html import format_html
import csv

# # Register your models here.


# # Actions
def export_to_csv(modeladmin, request, queryset):
    response= HttpResponse(
        content_type= 'text/csv'
    )
    response['Content-Disposition']= 'attachment; filename="orders.csv"'
    
    writer= csv.writer(response)
    writer.writerow(['ID', 'First Name', 'Last Name', 'Phone', 'Address',
        'Postal Code', 'Province', 'City', 'Created',
        'Updated', 'Paid'])
    
    
    for order in queryset:
        created = order.created.replace(tzinfo=None) if order.created else ""
        updated = order.updated.replace(tzinfo=None) if order.updated else ""
        writer.writerow(
            [order.id,
            order.firstname,
            order.lastname,
            order.phone,
            order.address,
            order.postal_code,
            order.province,
            order.city,
            created,
            updated,
            order.paid,
            ]) 
    return response





def export_to_excel(modeladmin, request, queryset):
    # نوع محتوای اکسل
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    # مهم: attachment; (نقطه‌ویرگول)
    response['Content-Disposition'] = 'attachment; filename="orders.xlsx"'

    # ساخت فایل اکسل
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Order'

    # هدر ستون‌ها
    columns = [
        'ID', 'First Name', 'Last Name', 'Phone', 'Address',
        'Postal Code', 'Province', 'City', 'Created',
        'Updated', 'Paid'
    ]
    ws.append(columns)

    # ردیف‌ها
    for order in queryset:
        created = order.created.replace(tzinfo=None) if order.created else ""
        updated = order.updated.replace(tzinfo=None) if order.updated else ""
        ws.append([
            order.id,
            order.firstname,
            order.lastname,
            order.phone,
            order.address,
            order.postal_code,
            order.province,
            order.city,
            created,
            updated,
            order.paid,
        ])

    wb.save(response)
    return response


def approve_return(modeladmin, request, queryset):
    # فقط سفارش‌هایی که درخواست مرجوعی دارند
    count= queryset.filter(status=Order.Status.Return_Requested).update(status=Order.Status.Returned)
    modeladmin.message_user(request, f'{count} مرجوعی تأیید شد.')


approve_return.short_description = 'تأیید مرجوعی سفارش‌های انتخاب‌شده'
export_to_excel.short_description = 'Export to Excel'
export_to_csv.short_description= 'Export to Csv' 



class OrderInline(admin.TabularInline):
    model= Orderitem
    extra= 0
    raw_id_fields= ['product']
    fields= ['product', 'size', 'quantity', 'price', 'weight']
    
    
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display= ['id','status', 'tracking_code', 'buyer','firstname', 'lastname', 'phone', 'address', 'postal_code', 'province', 'city', 'created', 'updated', 'paid', 'invoice']
    list_filter= ['status', 'created', 'updated', 'paid']
    list_editable= ['status', 'tracking_code']
    search_fields= ['id', 'phone', 'lastname', 'tracking_code']
    inlines= [OrderInline]
    readonly_fields= ['coupon', 'coupon_code', 'discount', 'shipped_at', 'cancel_reason', 'canceled_at',
                      'return_reason', 'return_description', 'return_requested_at']
    actions=[export_to_excel, export_to_csv, approve_return]

    def invoice(self, obj):
        return format_html('<a href="{}" target="_blank">فاکتور</a>', reverse('order:order_invoice', args=[obj.id]))

    invoice.short_description= 'فاکتور'
    
    

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display= ['id', 'get_buyer', 'get_price', 'buy_time', 'status']
    

    def get_buyer(self, obj):
        return obj.order.buyer
    
    
    def get_price(self, obj):
        return obj.order.get_finel_cost()



    get_buyer.short_description = ' Buyer'
    get_price.short_description = 'Price'