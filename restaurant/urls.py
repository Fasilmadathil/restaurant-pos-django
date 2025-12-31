from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('order/<int:table_id>/', views.create_order, name='create_order'),
    path('table/<int:table_id>/request_bill/', views.request_bill, name='request_bill'),
    path('kitchen/', views.kitchen_view, name='kitchen_view'),
    path('bill/<int:table_id>/', views.generate_bill, name='generate_bill'),
    path('bill/<int:bill_id>/pay/', views.pay_bill, name='pay_bill'),
    path('reports/', views.daily_report, name='daily_report'),
    path('menu/', views.menu_management, name='menu_management'),
    path('menu/item/add/', views.add_menu_item, name='add_menu_item'),
    path('menu/item/<int:item_id>/edit/', views.edit_menu_item, name='edit_menu_item'),
    path('menu/item/<int:item_id>/delete/', views.delete_menu_item, name='delete_menu_item'),
    path('menu/category/add/', views.add_category, name='add_category'),
    path('menu/category/<int:category_id>/delete/', views.delete_category, name='delete_category'),
]
