from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.paginator import Paginator
from django.db.models import Avg, Case, Count, FloatField, IntegerField, Max, Min, Q, Value, When
from django.db.models.functions import Coalesce
from django.http import JsonResponse
from django.shortcuts import redirect, render, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_POST
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.paginator import Paginator
from django.db.models import Avg, Case, Count, FloatField, IntegerField, Max, Min, Prefetch, Q, Value, When
from django.db.models.functions import Coalesce
from django.http import JsonResponse
from django.shortcuts import redirect, render, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from cart.cart import Cart
from cart.views import totals

from .models import *

PRODUCTS_PER_PAGE = 12
REVIEWS_SHOWN = 30
QUESTIONS_SHOWN = 20
QUESTIONS_PER_DAY = 5  # حداکثر پرسش هر کاربر در ۲۴ ساعت


from cart.cart import Cart
from cart.views import totals

from .models import *

PRODUCTS_PER_PAGE = 12
REVIEWS_SHOWN = 30

SORTS = {
    'new': ('-created', 'تازه‌ترین'),
    'cheap': ('new_price', 'ارزان‌ترین'),
    'expensive': ('-new_price', 'گران‌ترین'),
    'rating': ('-avg_rating', 'بیشترین امتیاز'),
}


def in_stock_first(queryset, *ordering):
    # کالاهای ناموجود آخر فهرست می‌روند
    return queryset.annotate(
        in_stock=Case(When(inventory__gt=0, then=Value(1)), default=Value(0), output_field=IntegerField())
    ).order_by('-in_stock', *ordering, '-id')


def with_rating(queryset):
    # میانگین و تعداد امتیازها برای نمایش روی کارت محصول
    return queryset.annotate(
        avg_rating=Coalesce(Avg('reviews__rating', filter=Q(reviews__approved=True)), 0.0, output_field=FloatField()),
        rating_count=Count('reviews', filter=Q(reviews__approved=True)),
    )


def normalize_query(text):
    """حروف عربی (ي ك) را فارسی می‌کند و فاصله‌های اضافه را برمی‌دارد"""
    text = str(text).replace('ي', 'ی').replace('ك', 'ک')
    return ' '.join(text.split())


def search_products(queryset, text):
    """همه کلمه‌ها باید در نام محصول یا نام دسته‌بندی باشند"""
    for word in normalize_query(text).split():
        queryset = queryset.filter(Q(name__icontains=word) | Q(category__name__icontains=word))
    return queryset


def to_int(value):
    """عدد را از متن می‌خواند (رقم فارسی و جداکننده هزارگان هم قبول است)؛ اگر نشد None"""
    digits = str(value).translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789'))
    digits = ''.join(ch for ch in digits if ch.isdigit())
    return int(digits) if digits else None


def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    products = with_rating(Product.objects.select_related('category').prefetch_related('images'))

    # فیلتر دسته‌بندی
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)

    # فیلتر جنسیت
    gender = request.GET.get('gender', '')
    if gender in (Product.Gender.MEN, Product.Gender.WOMEN):
        products = products.filter(gender__in=[gender, Product.Gender.UNISEX])

    query = normalize_query(request.GET.get('q', ''))
    if query:
        products = search_products(products, query)

    # فیلتر بازه قیمت (تومان)
    min_price = to_int(request.GET.get('min_price', ''))
    max_price = to_int(request.GET.get('max_price', ''))
    if min_price is not None and max_price is not None and min_price > max_price:
        min_price, max_price = max_price, min_price
    if min_price is not None:
        products = products.filter(new_price__gte=min_price)
    if max_price is not None:
        products = products.filter(new_price__lte=max_price)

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
        'min_price': min_price,
        'max_price': max_price,
        'price_bounds': Product.objects.aggregate(low=Min('new_price'), high=Max('new_price')),
    }
    return render(request, 'shop/list.html', context)


SUGGEST_LIMIT = 6


def search_suggest(request):
    """پیشنهاد نام محصول هنگام تایپ در کادر جستجو (JSON)"""
    query = normalize_query(request.GET.get('q', ''))
    if len(query) < 2:
        return JsonResponse({'results': []})
    products = in_stock_first(
        search_products(Product.objects.select_related('category').prefetch_related('images'), query), '-created'
    )[:SUGGEST_LIMIT]
    results = []
    for product in products:
        image = product.images.all()[0] if product.images.all() else None
        results.append({
            'name': product.name,
            'category': product.category.name,
            'url': product.get_absolute_url(),
            'price': product.new_price,
            'image': image.image_field.url if image else '',
            'in_stock': product.inventory > 0,
        })
    return JsonResponse({'results': results})


def product_detail(request, id, slug):
    product = get_object_or_404(Product.objects.prefetch_related('images', 'feature'), id=id, slug=slug)

    # مشابه = همان دسته‌بندی و همان جنسیت
    similar = Product.objects.filter(category=product.category).exclude(id=product.id)
    if product.gender in (Product.Gender.MEN, Product.Gender.WOMEN):
        similar = similar.filter(gender__in=[product.gender, Product.Gender.UNISEX])
    similar = in_stock_first(with_rating(similar), '-created').prefetch_related('images')[:4]

    # دیدگاه‌ها و امتیازها
    approved = product.reviews.filter(approved=True)
    summary = approved.aggregate(
        avg=Avg('rating'),
        count=Count('id'),
        recommended=Count('id', filter=Q(recommend=True)),
    )
    count = summary['count']
    by_star = dict(approved.values_list('rating').annotate(c=Count('id')))
    distribution = [
        {'star': star, 'count': by_star.get(star, 0), 'percent': round(by_star.get(star, 0) * 100 / count) if count else 0}
        for star in (5, 4, 3, 2, 1)
    ]

    reviews = list(approved.select_related('user')[:REVIEWS_SHOWN])
    # نشان «خریدار این کالا»: کاربری که این محصول را در یک سفارش پرداخت‌شده داشته
    from order.models import Orderitem
    buyers = set(Orderitem.objects.filter(
        product=product, order__paid=True, order__buyer__in=[r.user_id for r in reviews],
    ).values_list('order__buyer', flat=True))
    for review in reviews:
        review.is_buyer = review.user_id in buyers

    my_review = None
    if request.user.is_authenticated:
        my_review = product.reviews.filter(user=request.user).first()

    stock_alert = (
        not product.inventory and request.user.is_authenticated
        and StockAlert.objects.filter(user=request.user, product=product, notified_at__isnull=True).exists()
    )
    
    if request.user.is_authenticated:
        visible_q = Q(approved=True) | Q(user=request.user)
        visible_a = Q(approved=True) | Q(user=request.user)
    else:
        visible_q = Q(approved=True)
        visible_a = Q(approved=True)
    questions = list(
        product.questions.filter(visible_q).select_related('user')
        .prefetch_related(Prefetch('answers', queryset=Answer.objects.filter(visible_a).select_related('user')))[:QUESTIONS_SHOWN]
    )
    for question in questions:
        # پاسخ فروشگاه بالاتر از بقیه نشان داده می‌شود
        question.answer_list = sorted(question.answers.all(), key=lambda a: (not a.user.is_staff, a.created))
    question_count = product.questions.filter(approved=True).count()


    context = {
        'product': product,
        'questions': questions,
        'question_count': question_count,
        'stock_alert': stock_alert,
        'similar_post': similar,
        'reviews': reviews,
        'rating_avg': summary['avg'] or 0,
        'rating_count': count,
        'recommend_percent': round(summary['recommended'] * 100 / count) if count else 0,
        'distribution': distribution,
        'my_review': my_review,
    }
    return render(request, 'shop/detail.html', context)


@login_required
@require_POST
def review_submit(request, id):
    product = get_object_or_404(Product, id=id)
    try:
        rating = int(request.POST.get('rating', ''))
    except ValueError:
        rating = 0
    if not 1 <= rating <= 5:
        messages.error(request, 'لطفاً امتیاز خود را (از ۱ تا ۵ ستاره) انتخاب کنید.')
        return redirect(product.get_absolute_url() + '#reviews')

    Review.objects.update_or_create(
        product=product, user=request.user,
        defaults={
            'rating': rating,
            'recommend': request.POST.get('recommend', '1') == '1',
            'text': request.POST.get('text', '').strip()[:1000],
            'approved': True,
        },
    )
    messages.success(request, 'دیدگاه شما ثبت شد. ممنون!')
    return redirect(product.get_absolute_url() + '#reviews')


@login_required
@require_POST
def review_delete(request, id):
    product = get_object_or_404(Product, id=id)
    Review.objects.filter(product=product, user=request.user).delete()
    messages.success(request, 'دیدگاه شما حذف شد.')
    return redirect(product.get_absolute_url() + '#reviews')


@require_POST
def wishlist_toggle(request, id):
    if not request.user.is_authenticated:
        return JsonResponse({'success': False, 'login': reverse('order:verify_phone')}, status=401)
    product = get_object_or_404(Product, id=id)
    item, created = Wishlist.objects.get_or_create(user=request.user, product=product)
    if not created:
        item.delete()
    return JsonResponse({
        'success': True,
        'in_wishlist': created,
        'count': Wishlist.objects.filter(user=request.user).count(),
    })


@login_required
def wishlist(request):
    products = with_rating(
        Product.objects.filter(wishlists__user=request.user)
        .select_related('category').prefetch_related('images')
    ).order_by('-wishlists__created')
    return render(request, 'shop/wishlist.html', {'products': products})


@login_required
@require_POST
def stock_alert_toggle(request, id):
    product = get_object_or_404(Product, id=id)
    url = product.get_absolute_url()
    if product.inventory:
        messages.info(request, 'این کالا هم‌اکنون موجود است.', extra_tags='stock')
        return redirect(url)
    alert, created = StockAlert.objects.get_or_create(user=request.user, product=product)
    if created or alert.notified_at:
        # درخواست جدید، یا درخواستی که قبلاً پیامکش رفته و دوباره فعال می‌شود
        if not created:
            alert.notified_at = None
            alert.save(update_fields=['notified_at'])
        messages.success(request, f'وقتی موجود شد به شماره {request.user.phone} پیامک می‌دهیم.', extra_tags='stock')
    else:
        alert.delete()
        messages.info(request, 'اعلان موجودی لغو شد.', extra_tags='stock')
    return redirect(url)


COUPON_TRIES = 10  # تعداد حدس کد در هر ۱۰ دقیقه برای هر آی‌پی


@require_POST
def coupon_apply(request):
    cart = Cart(request)
    if not len(cart):
        return JsonResponse({'success': False, 'error': 'سبد خرید خالی است.'})

    key = f'coupon-tries:{request.META.get("REMOTE_ADDR", "")}'
    tries = cache.get(key, 0)
    if tries >= COUPON_TRIES:
        return JsonResponse({'success': False, 'error': 'تلاش‌های زیاد؛ چند دقیقه دیگر دوباره امتحان کنید.'})

    coupon = Coupon.objects.filter(code=normalize_code(request.POST.get('code', ''))).first()
    error = 'این کد تخفیف معتبر نیست.' if coupon is None else coupon.validate_for(cart.get_total_price(), request.user)
    if error:
        cache.set(key, tries + 1, 600)
        return JsonResponse({'success': False, 'error': error})

    request.session['coupon'] = coupon.code
    return JsonResponse(totals(cart))


@require_POST
def coupon_remove(request):
    request.session.pop('coupon', None)
    return JsonResponse(totals(Cart(request)))


def qa_redirect(product):
    return redirect(product.get_absolute_url() + '#qa')


@login_required
@require_POST
def question_submit(request, id):
    product = get_object_or_404(Product, id=id)
    text = request.POST.get('text', '').strip()
    if len(text) < 5:
        messages.error(request, 'پرسش را کمی کامل‌تر بنویسید (حداقل ۵ حرف).', extra_tags='qa')
        return qa_redirect(product)
    since = timezone.now() - timedelta(days=1)
    if Question.objects.filter(user=request.user, created__gte=since).count() >= QUESTIONS_PER_DAY:
        messages.error(request, 'تعداد پرسش‌های امروز شما به حد مجاز رسیده است. فردا دوباره امتحان کنید.', extra_tags='qa')
        return qa_redirect(product)
    # پرسش مدیر همان لحظه نمایش داده می‌شود، بقیه بعد از تأیید
    Question.objects.create(product=product, user=request.user, text=text[:300], approved=request.user.is_staff)
    if request.user.is_staff:
        messages.success(request, 'پرسش شما ثبت شد.', extra_tags='qa')
    else:
        messages.success(request, 'پرسش شما ثبت شد و بعد از تأیید مدیر نمایش داده می‌شود.', extra_tags='qa')
    return qa_redirect(product)


@login_required
@require_POST
def question_delete(request, id):
    question = get_object_or_404(Question, id=id, user=request.user)
    product = question.product
    question.delete()
    messages.success(request, 'پرسش شما حذف شد.', extra_tags='qa')
    return qa_redirect(product)


@login_required
@require_POST
def answer_submit(request, id):
    question = get_object_or_404(Question.objects.select_related('product'), id=id, approved=True)
    text = request.POST.get('text', '').strip()
    if len(text) < 3:
        messages.error(request, 'پاسخ را کمی کامل‌تر بنویسید.', extra_tags='qa')
        return qa_redirect(question.product)
    since = timezone.now() - timedelta(days=1)
    if Answer.objects.filter(user=request.user, created__gte=since).count() >= QUESTIONS_PER_DAY * 2:
        messages.error(request, 'تعداد پاسخ‌های امروز شما به حد مجاز رسیده است.', extra_tags='qa')
        return qa_redirect(question.product)
    Answer.objects.create(question=question, user=request.user, text=text[:500], approved=request.user.is_staff)
    if request.user.is_staff:
        messages.success(request, 'پاسخ شما ثبت شد.', extra_tags='qa')
    else:
        messages.success(request, 'پاسخ شما ثبت شد و بعد از تأیید مدیر نمایش داده می‌شود.', extra_tags='qa')
    return qa_redirect(question.product)