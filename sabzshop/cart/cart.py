from shop.models import Product

from .shipping import shipping_cost


def make_key(product_id, size):
    return f'{product_id}:{size}' if size else str(product_id)


def split_key(key):
    product_id, _, size = str(key).partition(':')
    return int(product_id), size


class Cart:
    def __init__(self, request):
        self.session = request.session
        self.user = getattr(request, 'user', None)
        cart = self.session.get('cart')
        if not cart:
            self.session['cart'] = {}
            cart = self.session['cart']
        self.cart = cart

    def quantity_of(self, product_id):
        # موجودی برای کل محصول است، پس سایزهای مختلف با هم جمع می‌شوند
        return sum(item['quantity'] for key, item in self.cart.items() if split_key(key)[0] == product_id)

    def add(self, product, size=''):
        """اگر موجودی کافی نباشد False برمی‌گرداند"""
        if self.quantity_of(product.id) >= product.inventory:
            return False
        key = make_key(product.id, size)
        item = self.cart.setdefault(key, {'quantity': 0})
        item['quantity'] += 1
        self.save()
        return True

    def decrease(self, key):
        if key in self.cart and self.cart[key]['quantity'] > 1:
            self.cart[key]['quantity'] -= 1
            self.save()

    def remove(self, key):
        if key in self.cart:
            del self.cart[key]
            self.save()

    def clear(self):
        self.cart = self.session['cart'] = {}
        self.session.pop('coupon', None)
        self.save()

    def prune(self):
        """کالاهای حذف‌شده، ناموجود یا بدون سایز را از سبد برمی‌دارد"""
        ids = [split_key(key)[0] for key in self.cart]
        products = {p.id: p for p in Product.objects.filter(id__in=ids).prefetch_related('feature')}
        left = {}
        changed = False
        for key in list(self.cart):
            product_id, size = split_key(key)
            product = products.get(product_id)
            quantity = self.cart[key]['quantity']
            allowed = 0
            if product and (size in product.sizes if product.sizes else not size):
                available = left.get(product_id, product.inventory)
                allowed = min(quantity, available)
                left[product_id] = available - allowed
            if allowed != quantity:
                changed = True
                if allowed:
                    self.cart[key]['quantity'] = allowed
                else:
                    del self.cart[key]
        if changed:
            self.save()
        return changed

    def __len__(self):
        return sum(item['quantity'] for item in self.cart.values())

    def __iter__(self):
        ids = [split_key(key)[0] for key in self.cart]
        products = {p.id: p for p in Product.objects.filter(id__in=ids).prefetch_related('images')}
        for key, item in list(self.cart.items()):
            product_id, size = split_key(key)
            product = products.get(product_id)
            if product is None:
                continue
            yield {
                'key': key,
                'product': product,
                'size': size,
                'quantity': item['quantity'],
                'price': product.new_price,
                'weight': product.weight,
                'total': product.new_price * item['quantity'],
            }

    def get_total_price(self):
        return sum(item['total'] for item in self)

    def get_total_weight(self):
        return sum(item['weight'] * item['quantity'] for item in self)

    def get_post_price(self):
        return shipping_cost(self.get_total_weight(), self.get_total_price())

    def get_coupon(self):
        """(کد تخفیف معتبر یا None، متن خطا)"""
        code = self.session.get('coupon')
        if not code:
            return None, ''
        from shop.models import Coupon
        coupon = Coupon.objects.filter(code=code).first()
        if coupon is None:
            return None, 'این کد تخفیف معتبر نیست.'
        error = coupon.validate_for(self.get_total_price(), self.user)
        return (None, error) if error else (coupon, '')

    @property
    def coupon(self):
        return self.get_coupon()[0]

    def get_discount(self):
        coupon = self.coupon
        return coupon.discount_for(self.get_total_price()) if coupon else 0

    def get_final_price(self):
        return self.get_total_price() - self.get_discount() + self.get_post_price()

    def save(self):
        self.session.modified = True