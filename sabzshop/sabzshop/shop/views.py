from django.core.paginator import Paginator
from django.db.models import Case, IntegerField, Value, When
from django.shortcuts import render, get_object_or_404

from .models import *

PRODUCTS_PER_PAGE = 12

SORTS = {
    'new': ('-created', 'تازه‌ترین'),
    'cheap': ('new_price', 'ارزان‌ترین'),
    'expensive': ('-new_price', 'گران‌ترین'),
}


def in_stock_first(queryset, *ordering):
    # کالاهای ناموجود آخر فهرست می‌روند
    return queryset.annotate(
        in_stock=Case(When(inventory__gt=0, then=Value(1)), default=Value(0), output_field=IntegerField())
    ).order_by('-in_stock', *ordering, '-id')


def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    products = Product.objects.select_related('category').prefetch_related('images')

    # فیلتر دسته‌بندی
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)

    # فیلتر جنسیت
    gender = request.GET.get('gender', '')
    if gender in (Product.Gender.MEN, Product.Gender.WOMEN):
        products = products.filter(gender__in=[gender, Product.Gender.UNISEX])

    query = request.GET.get('q', '').strip()
    if query:
        products = products.filter(name__icontains=query)

    # فیلتر موجودی
    if request.GET.get('available') == '1':
        products = products.filter(inventory__gt=0)

    sort = request.GET.get('sort', 'new')
    if sort not in SORTS:
        sort = 'new'
    products = in_stock_first(products, SORTS[sort][0])

    page = Paginator(products, PRODUCTS_PER_PAGE).get_page(request.GET.get('page'))

    # پارامترهای فعلی بدون شماره صفحه، برای لینک‌های صفحه‌بندی
    params = request.GET.copy()
    params.pop('page', None)

    context = {
        'category': category,
        'categoryes': categories,
        'products': page,
        'page': page,
        'query_string': params.urlencode(),
        'sort': sort,
        'sorts': [(key, value[1]) for key, value in SORTS.items()],
    }
    return render(request, 'shop/list.html', context)


def product_detail(request, id, slug):
    product = get_object_or_404(Product.objects.prefetch_related('images', 'feature'), id=id, slug=slug)

    # مشابه = همان دسته‌بندی و همان جنسیت
    similar = Product.objects.filter(category=product.category).exclude(id=product.id)
    if product.gender in (Product.Gender.MEN, Product.Gender.WOMEN):
        similar = similar.filter(gender__in=[product.gender, Product.Gender.UNISEX])
    similar = in_stock_first(similar, '-created').prefetch_related('images')[:4]

    return render(request, 'shop/detail.html', {'product': product, 'similar_post': similar})
