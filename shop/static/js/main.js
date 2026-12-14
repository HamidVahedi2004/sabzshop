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
        addButton.disabled = true;
        try {
            const data = await post(addButton.dataset.url);
            if (data.item_count === undefined) throw new Error('add failed');
            setText('item_count', fa(data.item_count));
            toast('به سبد خرید اضافه شد');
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
            const data = await post(url, {item_id: item.dataset.itemId, action});
            if (!data.success) throw new Error('update failed');
            setText('item_count', fa(data.item_count));
            setText('total_price', fa(data.total_price));
            setText('post_price', fa(data.final_price - data.total_price));
            setText('final_price', fa(data.final_price));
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
