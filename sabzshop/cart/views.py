from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_POST

from shop.models import Product

from .cart import Cart, split_key


def error(message):
    return JsonResponse({'success': False, 'error': message})


def totals(cart):
    coupon = cart.coupon
    total = cart.get_total_price()
    discount = coupon.discount_for(total) if coupon else 0
    post = cart.get_post_price()
    return {
        'success': True,
        'item_count': len(cart),
        'total_price': total,
        'post_price': post,
        'discount': discount,
        'coupon': coupon.code if coupon else '',
        'final_price': total - discount + post,
    }


@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    size = request.POST.get('size', '')
    sizes = product.sizes
    if sizes and size not in sizes:
        return error('لطفاً سایز را انتخاب کنید')
    if not sizes:
        size = ''
    cart = Cart(request)
    if not cart.add(product, size):
        return error('موجودی این کالا کافی نیست')
    return JsonResponse(totals(cart))


def cart_detail(request):
    cart = Cart(request)
    changed = cart.prune()
    return render(request, 'cart/cart_detail.html', {'cart': cart, 'changed': changed})


@require_POST
def update_quantity(request):
    key = request.POST.get('key', '')
    action = request.POST.get('action')
    cart = Cart(request)
    if key not in cart.cart:
        return error('این کالا در سبد نیست')

    if action == 'add':
        product_id, size = split_key(key)
        product = get_object_or_404(Product, id=product_id)
        if not cart.add(product, size):
            return error('موجودی این کالا کافی نیست')
    elif action == 'decrease':
        cart.decrease(key)

    line_total = next((item['total'] for item in cart if item['key'] == key), 0)
    return JsonResponse({**totals(cart), 'quantity': cart.cart[key]['quantity'], 'total': line_total})


@require_POST
def remove_item(request):
    cart = Cart(request)
    cart.remove(request.POST.get('key', ''))
    return JsonResponse(totals(cart))