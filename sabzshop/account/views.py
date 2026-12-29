from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import AddressForm, ProfileForm
from .models import Address


@login_required
def profile(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'مشخصات شما ذخیره شد.')
            return redirect('account:profile')
    else:
        form = ProfileForm(instance=request.user)
    return render(request, 'profile.html', {'form': form})


# ---------- آدرس‌های ذخیره‌شده ----------

def addresses_page(request, form, editing=None):
    return render(request, 'addresses.html', {
        'addresses': request.user.addresses.all(),
        'form': form,
        'editing': editing,
        'limit': Address.MAX_PER_USER,
    })


@login_required
def addresses(request):
    items = request.user.addresses.all()
    if request.method == 'POST':
        form = AddressForm(request.POST)
        if len(items) >= Address.MAX_PER_USER:
            messages.error(request, f'حداکثر {Address.MAX_PER_USER} آدرس می‌توانید ذخیره کنید. یکی را حذف کنید.')
            return redirect('account:addresses')
        if form.is_valid():
            with transaction.atomic():
                address = form.save(commit=False)
                address.user = request.user
                if not items:
                    address.is_default = True  # اولین آدرس خودکار پیش‌فرض است
                address.save()
            messages.success(request, 'آدرس ذخیره شد.')
            return redirect('account:addresses')
    else:
        form = AddressForm(initial={'firstname': request.user.first_name, 'lastname': request.user.last_name, 'phone': request.user.phone})
    return addresses_page(request, form)


@login_required
def address_edit(request, id):
    address = get_object_or_404(Address, id=id, user=request.user)
    if request.method == 'POST':
        form = AddressForm(request.POST, instance=address)
        if form.is_valid():
            form.save()
            messages.success(request, 'آدرس ویرایش شد.')
            return redirect('account:addresses')
    else:
        form = AddressForm(instance=address)
    return addresses_page(request, form, editing=address)


@login_required
@require_POST
def address_delete(request, id):
    with transaction.atomic():
        address = get_object_or_404(Address, id=id, user=request.user)
        was_default = address.is_default
        address.delete()
        if was_default:
            newest = request.user.addresses.first()
            if newest:
                newest.is_default = True
                newest.save()
    messages.success(request, 'آدرس حذف شد.')
    return redirect('account:addresses')


@login_required
@require_POST
def address_default(request, id):
    address = get_object_or_404(Address, id=id, user=request.user)
    address.is_default = True
    address.save()
    messages.success(request, 'آدرس پیش‌فرض تغییر کرد.')
    return redirect('account:addresses')