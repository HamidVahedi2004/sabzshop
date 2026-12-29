from django.urls import path

from . import views

app_name = 'account'

urlpatterns = [
    path('profile/', views.profile, name='profile'),
    path('addresses/', views.addresses, name='addresses'),
    path('addresses/<int:id>/edit/', views.address_edit, name='address_edit'),
    path('addresses/<int:id>/delete/', views.address_delete, name='address_delete'),
    path('addresses/<int:id>/default/', views.address_default, name='address_default'),
]