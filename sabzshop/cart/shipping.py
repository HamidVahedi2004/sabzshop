# قانون هزینه ارسال فقط همین‌جاست (سبد خرید و سفارش هر دو از این استفاده می‌کنند)

# ارسال رایگان برای خرید بالاتر از این مبلغ (تومان). None یعنی ارسال رایگان نداریم
FREE_SHIPPING_FROM = None


def shipping_cost(weight, goods_total):
    """وزن بر حسب گرم، مبلغ‌ها بر حسب تومان"""
    if goods_total <= 0:
        return 0
    if FREE_SHIPPING_FROM is not None and goods_total >= FREE_SHIPPING_FROM:
        return 0
    if weight <= 1000:
        return 82000
    if weight < 3000:
        return 100000
    return 172000
