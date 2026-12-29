from django.contrib import admin
from .models import *
# Register your models here.

admin.site.index_template = 'admin/dashboard_index.html'
admin.site.site_header = 'مدیریت سبزشاپ'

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