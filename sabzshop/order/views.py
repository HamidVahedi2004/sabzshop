import secrets
import time

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.db import transaction
from django.db.models import F
from django.db.models.functions import Greatest
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from zibal_payment.client import ZibalClient

from account.models import Address, ShopUser
from cart.cart import Cart
from cart.common.kavenegar import send_sms
from shop.models import Coupon, Product
from shop.stock import notify_restock

from .forms import OrderCreateForm, PhoneVerificationForm
from .models import Order, Orderitem, Transaction

OTP_LIFETIME = 120  # ثانیه
OTP_MAX_ATTEMPTS = 5


# ---------- ورود و ثبت‌نام با کد پیامکی ----------

def safe_next(request, url):
    if url and url_has_allowed_host_and_scheme(url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return url
    return reverse('order:order_create')


def verify_phone(request):
    if request.user.is_authenticated:
        return redirect(safe_next(request, request.GET.get('next')))

    if request.GET.get('next'):
        request.session['next'] = request.GET['next']

    if request.method == 'POST':
        form = PhoneVerificationForm(request.POST)
        if form.is_valid():
            phone = form.cleaned_data['phone']
            # حساب مدیر با پیامک وارد نمی‌شود
            if ShopUser.objects.filter(phone=phone, is_staff=True).exists():
                messages.error(request, 'ورود مدیر فقط از پنل مدیریت انجام می‌شود.')
                return redirect('order:verify_phone')

            # برای هر شماره هر یک دقیقه یک کد
            if not settings.DEBUG and not cache.add(f'otp:{phone}', 1, 60):
                messages.error(request, 'کد قبلاً ارسال شده است. یک دقیقه دیگر دوباره تلاش کنید.')
                return redirect('order:verify_phone')

            code = f'{secrets.randbelow(10 ** 6):06d}'
            request.session['otp'] = {'phone': phone, 'code': code, 'expire': time.time() + OTP_LIFETIME, 'attempts': 0}

            if settings.DEBUG:
                # فقط در حالت توسعه کد روی صفحه نمایش داده می‌شود
                messages.info(request, f'کد تأیید (حالت تست): {code}')
            elif send_sms(phone, f'کد تأیید مدرن شاپ: {code}'):
                messages.info(request, 'کد تأیید پیامک شد.')
            else:
                cache.delete(f'otp:{phone}')
                del request.session['otp']
                messages.error(request, 'ارسال پیامک ممکن نشد. بعداً تلاش کنید.')
                return redirect('order:verify_phone')
            return redirect('order:verify_code')
    else:
        form = PhoneVerificationForm()
    return render(request, 'verify_phone.html', {'form': form})


def verify_code(request):
    otp = request.session.get('otp')
    if not otp:
        return redirect('order:verify_phone')

    if request.method == 'POST':
        if time.time() > otp['expire'] or otp['attempts'] >= OTP_MAX_ATTEMPTS:
            del request.session['otp']
            messages.error(request, 'کد منقضی شده است. دوباره درخواست دهید.')
            return redirect('order:verify_phone')

        if secrets.compare_digest(request.POST.get('code', '').strip().encode(), otp['code'].encode()):
            user = ShopUser.objects.filter(phone=otp['phone']).first()
            if user is None:
                user = ShopUser.objects.create_user(phone=otp['phone'])  # بدون رمز عبور
            if user.is_staff or not user.is_active:
                messages.error(request, 'این حساب اجازه ورود ندارد.')
                return redirect('order:verify_phone')
            next_url = safe_next(request, request.session.pop('next', None))
            del request.session['otp']
            login(request, user)
            return redirect(next_url)

        otp['attempts'] += 1
        request.session.modified = True
        messages.error(request, 'کد تأیید اشتباه است.')

    return render(request, 'verify_code.html')


@require_POST
def logout_view(request):
    logout(request)
    return redirect('shop:product_list')


# ---------- ثبت سفارش ----------

def save_address(user, order):
    """مشخصات سفارش را به‌عنوان آدرس جدید ذخیره می‌کند، مگر تکراری یا بیش از سقف باشد"""
    fields = {
        'firstname': order.firstname, 'lastname': order.lastname, 'phone': order.phone,
        'province': order.province[:100], 'city': order.city[:100],
        'address': order.address, 'postal_code': order.postal_code,
    }
    existing = user.addresses.all()
    if existing.count() >= Address.MAX_PER_USER or existing.filter(**fields).exists():
        return
    Address.objects.create(
        user=user, title=f'آدرس {existing.count() + 1}'.translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')),
        is_default=not existing.exists(), **fields,
    )


@login_required
def order_create(request):
    cart = Cart(request)
    if cart.prune():
        messages.info(request, 'سبد خرید به‌روز شد؛ لطفاً دوباره بررسی کنید.')
        return redirect('cart:cart_detail')
    if not len(cart):
        return redirect('cart:cart_detail')

    # کد تخفیف ذخیره‌شده هنوز معتبر است؟
    coupon, coupon_error = cart.get_coupon()
    if request.session.get('coupon') and coupon is None:
        request.session.pop('coupon', None)
        messages.info(request, coupon_error or 'کد تخفیف دیگر معتبر نیست.')
        return redirect('cart:cart_detail')

    saved = list(request.user.addresses.all())
    selected = None

    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                order = form.save(commit=False)
                order.buyer = request.user
                if coupon:
                    order.coupon = coupon
                    order.coupon_code = coupon.code
                    order.discount = cart.get_discount()
                order.save()
                for item in cart:
                    Orderitem.objects.create(
                        order=order,
                        product=item['product'],
                        size=item['size'],
                        price=item['price'],
                        quantity=item['quantity'],
                        weight=item['weight'],
                    )
            # ذخیره آدرس برای سفارش‌های بعدی (اگر خواسته شده و تکراری یا بیش از حد مجاز نیست)
            if request.POST.get('save_address'):
                save_address(request.user, order)
            # پروفایل خالی با مشخصات این سفارش پر می‌شود
            user = request.user
            if not (user.first_name or user.last_name or user.address):
                user.first_name, user.last_name = order.firstname[:25], order.lastname[:25]
                user.address = f'{order.province}، {order.city}، {order.address}'
                user.save(update_fields=['first_name', 'last_name', 'address'])
            request.session['order_id'] = order.id
            return redirect('order:pay')
    else:
        # آدرس پیش‌فرض، وگرنه مشخصات سفارش قبلی، وگرنه مشخصات پروفایل
        default = saved[0] if saved else None
        last_order = Order.objects.filter(buyer=request.user).order_by('-created').first()
        if default:
            form = OrderCreateForm(initial={k: v for k, v in default.as_dict().items() if k not in ('id', 'title')})
            selected = default.id
        elif last_order:
            form = OrderCreateForm(instance=last_order)
        else:
            user = request.user
            form = OrderCreateForm(initial={
                'firstname': user.first_name, 'lastname': user.last_name,
                'phone': user.phone, 'address': user.address,
            })

    return render(request, 'order_create.html', {
        'form': form, 'cart': cart,
        'addresses': saved,
        'addresses_json': [a.as_dict() for a in saved],
        'selected': selected,
        'can_save_address': len(saved) < Address.MAX_PER_USER,
    })


# ---------- پرداخت (درگاه آزمایشی زیبال) ----------

MERCHANT_ID = 'zibal'  # مرچنت آزمایشی؛ برای پرداخت واقعی کد مرچنت خودتان


def zibal():
    return ZibalClient(merchant_id=MERCHANT_ID, sandbox=True)


def to_rial(toman):
    return int(toman) * 10


def payment_failed(request, message):
    return render(request, 'payment-tracking.html', {'success': False, 'message': message})


@login_required
def send_payment_request(request):
    order = get_object_or_404(Order, id=request.session.get('order_id'), buyer=request.user)
    if order.paid or order.status == Order.Status.Canceled:
        return redirect('order:order_detail', order.id)

    amount = order.get_finel_cost()  # تومان
    description = f'سفارش {order.id}'
    try:
        client = zibal()
        response = client.payment_request(
            amount=to_rial(amount),  # درگاه مبلغ را به ریال می‌گیرد
            callback_url=request.build_absolute_uri(reverse('order:verify')),
            description=description,
        )
        track_id = response['trackId']
        Transaction.objects.create(order=order, price=amount, track_id=str(track_id))
        return redirect(client.generate_payment_url(track_id))
    except Exception as e:  # خطای شبکه یا درگاه
        print('PAYMENT REQUEST ERROR:', e)
        return payment_failed(request, 'اتصال به درگاه پرداخت برقرار نشد.')


def verify_payment(request):
    track_id = request.GET.get('trackId', '')
    payment = Transaction.objects.filter(track_id=track_id).select_related('order').first() if track_id else None
    if payment is None:
        return payment_failed(request, 'تراکنش پیدا نشد.')

    if payment.status != 'success':
        if request.GET.get('success') != '1':
            Transaction.objects.filter(pk=payment.pk, status='pending').update(status='failed')
            return payment_failed(request, 'پرداخت انجام نشد یا لغو شد.')
        try:
            result = zibal().payment_verify(track_id)
        except Exception as e:
            print('PAYMENT VERIFY ERROR:', e)
            return payment_failed(request, 'تأیید پرداخت ممکن نشد. اگر پولی کم شده، با پشتیبانی تماس بگیرید.')

        paid_amount = result.get('amount')
        if result.get('result') != 100 or (paid_amount is not None and int(paid_amount) != to_rial(payment.price)):
            Transaction.objects.filter(pk=payment.pk, status='pending').update(status='failed')
            return payment_failed(request, 'پرداخت تأیید نشد.')

        complete_payment(payment.pk)
        payment.refresh_from_db()
        ref_number = result.get('refNumber')
    else:
        ref_number = None  # صفحه دوباره باز شده و سفارش قبلاً ثبت شده است

    if request.session.get('order_id') == payment.order_id:
        Cart(request).clear()
        del request.session['order_id']

    return render(request, 'payment-tracking.html', {
        'success': True,
        'ref_number': ref_number or track_id,
        'order_id': payment.order_id,
    })


@transaction.atomic
def complete_payment(transaction_id):
    # قفل ردیف‌ها تا یک پرداخت دو بار از موجودی کم نکند
    payment = Transaction.objects.select_for_update().get(pk=transaction_id)
    if payment.status == 'success':
        return
    order = Order.objects.select_for_update().get(pk=payment.order_id)
    payment.status = 'success'
    payment.save()
    if order.paid:
        return
    order.paid = True
    order.save()
    if order.status == Order.Status.Canceled:
        # سفارش در فاصله پرداخت لغو شده؛ موجودی کم نشده و مبلغ باید بازگردانده شود
        return
    if order.coupon_id:
        Coupon.objects.filter(pk=order.coupon_id).update(used_count=F('used_count') + 1)
    for item in order.items.all():
        Product.objects.filter(pk=item.product_id).update(inventory=Greatest(F('inventory') - item.quantity, 0))


@login_required
def order_list(request):
    orders = Order.objects.filter(buyer=request.user).prefetch_related('items')
    return render(request, 'order_list.html', {'orders': orders})


@login_required
def order_detail(request, id):
    order = get_object_or_404(Order, id=id, buyer=request.user)
    return render(request, 'order_detail.html', {
        'order': order,
        'cancel_reasons': Order.CANCEL_REASONS,
        'return_reasons': Order.RETURN_REASONS,
        'return_days': Order.RETURN_DAYS,
    })
    

@login_required
def order_invoice(request, id):
    """فاکتور قابل چاپ؛ فقط برای خریدار همان سفارش یا مدیر"""
    orders = Order.objects.prefetch_related('items__product')
    if request.user.is_staff:
        order = get_object_or_404(orders, id=id)
    else:
        order = get_object_or_404(orders, id=id, buyer=request.user)
    payment = order.transaction.filter(status='success').first()
    return render(request, 'order_invoice.html', {'order': order, 'items': order.items.all(), 'payment': payment})

# ---------- لغو سفارش و مرجوعی ----------

@login_required
@require_POST
def order_cancel(request, id):
    reasons = dict(Order.CANCEL_REASONS)
    with transaction.atomic():
        order = get_object_or_404(Order.objects.select_for_update(), id=id, buyer=request.user)
        if not order.can_cancel():
            messages.error(request, 'این سفارش دیگر قابل لغو نیست.')
            return redirect('order:order_detail', order.id)
        order.status = Order.Status.Canceled
        order.canceled_at = timezone.now()
        order.cancel_reason = reasons.get(request.POST.get('reason'), reasons['other'])
        order.save()
        back_in_stock = []
        if order.paid:
            # کالاها به انبار برمی‌گردند و کد تخفیف دوباره قابل استفاده می‌شود
            ids = [item.product_id for item in order.items.all()]
            back_in_stock = list(Product.objects.filter(pk__in=ids, inventory=0).values_list('pk', flat=True))
            for item in order.items.all():
                Product.objects.filter(pk=item.product_id).update(inventory=F('inventory') + item.quantity)
            if order.coupon_id:
                Coupon.objects.filter(pk=order.coupon_id, used_count__gt=0).update(used_count=F('used_count') - 1)
    for product in Product.objects.filter(pk__in=back_in_stock):
        notify_restock(product)  # کالای ناموجودی که با لغو سفارش دوباره موجود شد
    messages.success(request, 'سفارش لغو شد.' + (' مبلغ پرداختی به شما بازگردانده می‌شود.' if order.paid else ''))
    return redirect('order:order_detail', order.id)


@login_required
@require_POST
def order_return(request, id):
    reasons = dict(Order.RETURN_REASONS)
    with transaction.atomic():
        order = get_object_or_404(Order.objects.select_for_update(), id=id, buyer=request.user)
        if not order.can_request_return():
            messages.error(request, 'مهلت درخواست مرجوعی این سفارش گذشته یا امکان آن وجود ندارد.')
            return redirect('order:order_detail', order.id)
        reason = request.POST.get('reason', '')
        description = request.POST.get('description', '').strip()[:500]
        if reason not in reasons:
            messages.error(request, 'دلیل مرجوعی را انتخاب کنید.')
            return redirect('order:order_detail', order.id)
        if reason == 'other' and not description:
            messages.error(request, 'برای «سایر موارد» لطفاً توضیح بنویسید.')
            return redirect('order:order_detail', order.id)
        order.status = Order.Status.Return_Requested
        order.return_reason = reason
        order.return_description = description
        order.return_requested_at = timezone.now()
        order.save()
    messages.success(request, 'درخواست مرجوعی ثبت شد. نتیجه را از همین صفحه پیگیری کنید.')
    return redirect('order:order_detail', order.id)