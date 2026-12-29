from datetime import timedelta

from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import ExpressionWrapper, F, IntegerField, Sum
from django.shortcuts import render
from django.utils import timezone

from order.models import Order, Orderitem
from shop.models import Product

INACTIVE = [Order.Status.Canceled, Order.Status.Returned]  # سفارش‌های لغو یا مرجوع‌شده در آمار فروش نمی‌آیند
LOW_STOCK = 3  # موجودی این عدد یا کمتر هشدار می‌گیرد

LINE_TOTAL = ExpressionWrapper(F('price') * F('quantity'), output_field=IntegerField())


def sales(items):
    """مجموع فروش (تومان) و تعداد قلم کالاهای یک queryset از Orderitem"""
    data = items.aggregate(total=Sum(LINE_TOTAL), count=Sum('quantity'))
    return data['total'] or 0, data['count'] or 0


@staff_member_required
def dashboard(request):
    today = timezone.localdate()
    paid_items = Orderitem.objects.filter(order__paid=True).exclude(order__status__in=INACTIVE)

    # فروش هر یک از ۷ روز اخیر
    days = []
    for back in range(6, -1, -1):
        day = today - timedelta(days=back)
        total, _ = sales(paid_items.filter(order__created__date=day))
        days.append({'day': day, 'total': total})
    biggest = max((d['total'] for d in days), default=0) or 1
    for d in days:
        d['percent'] = round(d['total'] * 100 / biggest)

    today_total, today_count = sales(paid_items.filter(order__created__date=today))
    month_total, month_count = sales(paid_items.filter(order__created__date__gte=today - timedelta(days=29)))

    top_products = (
        paid_items.values('product__id', 'product__name')
        .annotate(sold=Sum('quantity'), revenue=Sum(LINE_TOTAL))
        .order_by('-sold')[:5]
    )

    context = {
        **admin.site.each_context(request),
        'title': 'داشبورد فروش',
        'today_total': today_total,
        'today_orders': Order.objects.filter(paid=True, created__date=today).exclude(status__in=INACTIVE).count(),
        'month_total': month_total,
        'month_orders': Order.objects.filter(paid=True, created__date__gte=today - timedelta(days=29)).exclude(status__in=INACTIVE).count(),
        'waiting': Order.objects.filter(paid=True, status=Order.Status.Pending_Review).count(),
        'unpaid': Order.objects.filter(paid=False).exclude(status=Order.Status.Canceled).count(),
        'days': days,
        'top_products': top_products,
        'low_stock': Product.objects.filter(inventory__lte=LOW_STOCK).order_by('inventory', 'name')[:10],
        'low_count': Product.objects.filter(inventory__lte=LOW_STOCK).count(),
        'low_limit': LOW_STOCK,
        'last_orders': Order.objects.filter(paid=True).exclude(status__in=INACTIVE).select_related('buyer')[:5],
    }
    return render(request, 'admin/dashboard.html', context)