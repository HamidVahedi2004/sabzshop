// توکن از تگ {% csrf_token %} در base.html خوانده می‌شود
const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;

async function post(url, data = {}) {
    const response = await fetch(url, {
        method: 'POST',
        headers: {'X-CSRFToken': csrfToken},
        body: new URLSearchParams(data),
    });
    if (!response.ok) throw new Error(response.status);
    return response.json();
}

let toastTimer;
function toast(message) {
    const box = document.getElementById('toast');
    box.textContent = message;
    box.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => box.classList.remove('show'), 2500);
}

const setText = (id, text) => {
    const element = document.getElementById(id);
    if (element) element.textContent = text;
};
// عدد خام سرور را با رقم فارسی نشان می‌دهد
const fa = number => Number(number).toLocaleString('fa-IR');
const failed = () => toast('خطایی رخ داد. دوباره تلاش کنید.');

// صفحه محصول: افزودن به سبد
const addButton = document.getElementById('add-cart');
if (addButton) {
    addButton.addEventListener('click', async () => {
        const size = document.querySelector('#sizes input:checked');
        if (document.getElementById('sizes') && !size) {
            toast('لطفاً سایز را انتخاب کنید');
            return;
        }
        addButton.disabled = true;
        try {
            const data = await post(addButton.dataset.url, {size: size ? size.value : ''});
            if (data.success) {
                setText('item_count', fa(data.item_count));
                toast('به سبد خرید اضافه شد');
            } else {
                toast(data.error);
            }
        } catch {
            failed();
        }
        addButton.disabled = false;
    });
}

// صفحه محصول: تعویض عکس
document.querySelectorAll('.thumbs button').forEach(button => {
    button.addEventListener('click', () => {
        document.getElementById('main-photo').src = button.dataset.src;
    });
});

// صفحه سبد خرید: جمع‌ها، تخفیف و کادر کد تخفیف را از جواب سرور به‌روز می‌کند
function renderTotals(data) {
    setText('total_price', fa(data.total_price));
    setText('post_price', fa(data.post_price));
    setText('discount_price', fa(data.discount));
    setText('final_price', fa(data.final_price));
    const row = document.getElementById('discount_row');
    if (row) row.hidden = !data.discount;
    const form = document.getElementById('coupon-form');
    if (form) {
        form.hidden = Boolean(data.coupon);
        document.getElementById('coupon-applied').hidden = !data.coupon;
        setText('coupon-code', data.coupon);
    }
}

// سبد خرید: زیاد، کم و حذف
const cart = document.getElementById('cart-content');
if (cart) {
    cart.addEventListener('click', async event => {
        const button = event.target.closest('[data-action]');
        if (!button) return;
        const item = button.closest('.item');
        const action = button.dataset.action;
        const url = action === 'remove' ? cart.dataset.removeUrl : cart.dataset.updateUrl;
        try {
            const data = await post(url, {key: item.dataset.key, action});
            if (!data.success) {
                toast(data.error);
                return;
            }
            setText('item_count', fa(data.item_count));
            renderTotals(data);
            if (action === 'remove') {
                item.remove();
                if (data.item_count === 0) {
                    cart.remove();
                    document.getElementById('cart-empty').hidden = false;
                }
            } else {
                item.querySelector('.quantity').textContent = fa(data.quantity);
                item.querySelector('.line-total').textContent = fa(data.total);
            }
        } catch {
            failed();
        }
    });
}

// سبد خرید: ثبت و حذف کد تخفیف
const couponBox = document.getElementById('coupon');
if (couponBox) {
    const showError = message => {
        const box = document.getElementById('coupon-error');
        box.textContent = message || '';
        box.hidden = !message;
    };
    document.getElementById('coupon-form').addEventListener('submit', async event => {
        event.preventDefault();
        const field = document.getElementById('coupon-field');
        if (!field.value.trim()) {
            showError('کد تخفیف را وارد کنید.');
            return;
        }
        try {
            const data = await post(couponBox.dataset.applyUrl, {code: field.value});
            if (!data.success) {
                showError(data.error);
                return;
            }
            showError('');
            field.value = '';
            renderTotals(data);
            toast('کد تخفیف اعمال شد');
        } catch {
            failed();
        }
    });
    document.getElementById('coupon-remove').addEventListener('click', async () => {
        try {
            renderTotals(await post(couponBox.dataset.removeUrl));
            showError('');
        } catch {
            failed();
        }
    });
}

// جستجوی هوشمند: پیشنهاد محصول هنگام تایپ
const searchInput = document.querySelector('.search input[name=q]');
if (searchInput && searchInput.dataset.suggestUrl) {
    const panel = document.getElementById('suggest');
    const searchForm = searchInput.closest('form');
    let timer, controller, active = -1;
    const links = () => [...panel.querySelectorAll('a')];
    const close = () => { panel.hidden = true; active = -1; };
    const mark = () => links().forEach((link, i) => link.classList.toggle('on', i === active));

    function render(items, text) {
        panel.replaceChildren();
        active = -1;
        if (!items.length) {
            const empty = document.createElement('div');
            empty.className = 'suggest-empty';
            empty.textContent = 'محصولی پیدا نشد';
            panel.append(empty);
        }
        items.forEach(item => {
            const link = document.createElement('a');
            link.className = 'suggest-item';
            link.href = item.url;
            if (item.image) {
                const img = document.createElement('img');
                img.src = item.image;
                img.alt = '';
                link.append(img);
            }
            const info = document.createElement('span');
            const name = document.createElement('b');
            name.textContent = item.name;
            const meta = document.createElement('small');
            meta.textContent = item.category + ' · ' + (item.in_stock ? fa(item.price) + ' تومان' : 'ناموجود');
            info.append(name, meta);
            link.append(info);
            panel.append(link);
        });
        if (items.length) {
            const all = document.createElement('a');
            all.className = 'suggest-all';
            all.href = searchForm.action + '?q=' + encodeURIComponent(text);
            all.textContent = 'دیدن همه نتایج';
            panel.append(all);
        }
        panel.hidden = false;
    }

    searchInput.addEventListener('input', () => {
        clearTimeout(timer);
        const text = searchInput.value.trim();
        if (text.length < 2) {
            close();
            return;
        }
        timer = setTimeout(async () => {
            if (controller) controller.abort();
            controller = new AbortController();
            try {
                const response = await fetch(searchInput.dataset.suggestUrl + '?q=' + encodeURIComponent(text), {signal: controller.signal});
                if (response.ok) render((await response.json()).results, text);
            } catch {
                /* درخواست قبلی لغو شده یا شبکه قطع است */
            }
        }, 250);
    });
    searchInput.addEventListener('keydown', event => {
        const items = links();
        if (event.key === 'Escape') {
            close();
        } else if ((event.key === 'ArrowDown' || event.key === 'ArrowUp') && !panel.hidden && items.length) {
            event.preventDefault();
            active = (active + (event.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length;
            mark();
        } else if (event.key === 'Enter' && active >= 0) {
            event.preventDefault();
            location.href = items[active].href;
        }
    });
    searchInput.addEventListener('focus', () => {
        if (panel.children.length && searchInput.value.trim().length >= 2) panel.hidden = false;
    });
    document.addEventListener('click', event => {
        if (!searchForm.contains(event.target)) close();
    });
}

// موبایل: باز و بسته کردن فیلترها
const filterToggle = document.getElementById('filter-toggle');
if (filterToggle) {
    filterToggle.addEventListener('click', () => {
        const open = document.getElementById('sidebar').classList.toggle('open');
        filterToggle.setAttribute('aria-expanded', open);
    });
}

// منوی کاربر: با کلیک بیرون از آن بسته می‌شود
document.addEventListener('click', event => {
    document.querySelectorAll('.usermenu[open]').forEach(menu => {
        if (!menu.contains(event.target)) menu.removeAttribute('open');
    });
});

// علاقه‌مندی: قلب روی کارت محصول و صفحه محصول
document.addEventListener('click', async event => {
    const heart = event.target.closest('.heart');
    if (!heart) return;
    event.preventDefault();
    try {
        const response = await fetch(heart.dataset.url, {method: 'POST', headers: {'X-CSRFToken': csrfToken}});
        const data = await response.json();
        if (response.status === 401) {
            location.href = data.login + '?next=' + encodeURIComponent(location.pathname + location.search);
            return;
        }
        if (!data.success) throw new Error();
        heart.classList.toggle('on', data.in_wishlist);
        heart.setAttribute('aria-pressed', data.in_wishlist);
        toast(data.in_wishlist ? 'به علاقه‌مندی‌ها اضافه شد' : 'از علاقه‌مندی‌ها حذف شد');
        // در صفحه علاقه‌مندی‌ها، کارت حذف‌شده از لیست برداشته می‌شود
        if (!data.in_wishlist && heart.closest('[data-wishlist-page]')) {
            heart.closest('.card').remove();
            if (!document.querySelector('[data-wishlist-page] .card')) location.reload();
        }
    } catch {
        failed();
    }
});