from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('order/create/<int:table_id>/', views.create_order, name='create_order'),
    path('order/<int:order_id>/', views.order_detail, name='order_detail'),
    path('order/<int:order_id>/add/', views.add_item, name='add_item'),
    path('bill/generate/<int:order_id>/', views.generate_bill, name='generate_bill'),
    path('bill/<int:bill_id>/', views.bill_detail, name='bill_detail'),
    path('bill/pay/<int:bill_id>/', views.pay_bill, name='pay_bill'),
    
    path('kitchen/', views.kitchen_dashboard, name='kitchen_dashboard'),
    path('kitchen/update/<int:order_id>/<str:status>/', views.update_order_status, name='update_order_status'),
]
