from . import views
from django.urls import path

app_name="order"

urlpatterns = [
    path('verify-phone', views.verify_phone, name="verify_phone"),
    path('verify-code', views.verify_code, name="verify_code"),
    path('logout', views.logout_view, name="logout"),
    path('order-create', views.order_create, name="order_create"),
    path('pay/', views.send_payment_request, name='pay'),
    path('verify/', views.verify_payment, name='verify'),
    path('order_list/', views.order_list, name='order_list'),
    path('order_detail/<int:id>', views.order_detail, name='order_detail'),
    path('order_invoice/<int:id>', views.order_invoice, name='order_invoice'),
    path('order_cancel/<int:id>', views.order_cancel, name='order_cancel'),
    path('order_return/<int:id>', views.order_return, name='order_return'),
]