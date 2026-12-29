from django.contrib import admin
from .models import *
# Register your models here.

admin.site.index_template = 'admin/dashboard_index.html'
admin.site.site_header = 'مدیریت مدرن شاپ'

class ImageInline(admin.TabularInline):
    model= Image
    extra=0


class FeatureInline(admin.TabularInline):
    model= Productfeature
    extra=0


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display= ['name', 'slug']
    prepopulated_fields= {'slug':('name',)}
    

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display= ['name', 'category', 'gender', 'inventory', 'weight', 'new_price', 'created']
    list_editable= ['gender', 'inventory', 'weight']
    list_filter= ['category', 'gender', 'created', 'updated']
    search_fields= ['name']
    prepopulated_fields= {'slug':('name',)}
    inlines=[ImageInline, FeatureInline]


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display= ['product', 'user', 'rating', 'recommend', 'approved', 'created']
    list_editable= ['approved']
    list_filter= ['approved', 'rating', 'recommend', 'created']
    search_fields= ['product__name', 'user__phone', 'text']
    raw_id_fields= ['product', 'user']


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display= ['user', 'product', 'created']
    search_fields= ['product__name', 'user__phone']
    raw_id_fields= ['product', 'user']


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display= ['code', 'kind', 'value', 'min_order', 'used_count', 'usage_limit', 'expires', 'active']
    list_editable= ['active']
    list_filter= ['kind', 'active']
    search_fields= ['code']
    readonly_fields= ['used_count']


@admin.register(StockAlert)
class StockAlertAdmin(admin.ModelAdmin):
    list_display= ['product', 'user', 'created', 'notified_at']
    list_filter= ['notified_at', 'created']
    search_fields= ['product__name', 'user__phone']
    raw_id_fields= ['product', 'user']


class AnswerInline(admin.TabularInline):
    model= Answer
    extra=1
    fields= ['text', 'user', 'approved', 'created']
    readonly_fields= ['user', 'created']


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display= ['short_text', 'product', 'user', 'approved', 'answer_count', 'created']
    list_editable= ['approved']
    list_filter= ['approved', 'created']
    search_fields= ['text', 'product__name', 'user__phone']
    raw_id_fields= ['product', 'user']
    inlines= [AnswerInline]
    actions= ['approve_selected']

    def short_text(self, obj):
        return obj.text[:50]

    def answer_count(self, obj):
        return obj.answers.count()

    def approve_selected(self, request, queryset):
        count= queryset.update(approved=True)
        self.message_user(request, f'{count} پرسش تأیید شد.')

    def save_formset(self, request, form, formset, change):
        # پاسخی که مدیر از همین صفحه می‌نویسد: به نام مدیر و فوراً نمایش داده می‌شود
        for obj in formset.save(commit=False):
            if isinstance(obj, Answer) and not obj.pk:
                obj.user= request.user
                obj.approved= True
            obj.save()
        for obj in formset.deleted_objects:
            obj.delete()
        formset.save_m2m()

    short_text.short_description= 'پرسش'
    answer_count.short_description= 'تعداد پاسخ'
    approve_selected.short_description= 'تأیید پرسش‌های انتخاب‌شده'


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display= ['short_text', 'question', 'user', 'approved', 'created']
    list_editable= ['approved']
    list_filter= ['approved', 'created']
    search_fields= ['text', 'user__phone']
    raw_id_fields= ['question', 'user']

    def short_text(self, obj):
        return obj.text[:50]

    short_text.short_description= 'پاسخ'