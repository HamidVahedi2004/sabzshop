from . import views
from django.urls import path
from django.views.generic import TemplateView

app_name="shop"

urlpatterns = [
    path('', views.product_list, name='product_list'),
    path('products/<slug:category_slug>', views.product_list, name='product_list_by_category'),
    path('product/<int:id>/<slug:slug>', views.product_detail, name='product_detail'),
    path('search/suggest/', views.search_suggest, name='search_suggest'),
    path('wishlist/', views.wishlist, name='wishlist'),
    path('wishlist/toggle/<int:id>/', views.wishlist_toggle, name='wishlist_toggle'),
    path('review/<int:id>/', views.review_submit, name='review_submit'),
    path('review/<int:id>/delete/', views.review_delete, name='review_delete'),
    path('question/<int:id>/', views.question_submit, name='question_submit'),
    path('question/<int:id>/delete/', views.question_delete, name='question_delete'),
    path('answer/<int:id>/', views.answer_submit, name='answer_submit'),
    path('stock-alert/<int:id>/', views.stock_alert_toggle, name='stock_alert'),
    path('coupon/apply/', views.coupon_apply, name='coupon_apply'),
    path('coupon/remove/', views.coupon_remove, name='coupon_remove'),
    path('contact/', TemplateView.as_view(template_name='pages/contact.html'), name='contact'),
    path('rules/', TemplateView.as_view(template_name='pages/rules.html'), name='rules'),
    path('faq/', TemplateView.as_view(template_name='pages/faq.html'), name='faq'),
]