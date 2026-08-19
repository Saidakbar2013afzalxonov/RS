from django.urls import path

from . import views

app_name = 'restaurants'

urlpatterns = [
    path('', views.restaurant_list, name='list'),
    path('create/', views.create_restaurant, name='create'),
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/edit/', views.edit_restaurant, name='edit'),
    path('admin/tables/', views.manage_tables, name='manage_tables'),
    path('admin/staff/', views.manage_staff, name='manage_staff'),
    path('admin/analytics/', views.analytics, name='analytics'),
    path('chef/', views.chef_dashboard, name='chef_dashboard'),
    path('chef/item/<int:item_id>/update/', views.chef_update_item, name='chef_update_item'),
    path('chef/order/<int:order_id>/update/', views.chef_update_order, name='chef_update_order'),
    path('<slug:slug>/', views.restaurant_detail, name='detail'),
    path('<slug:slug>/table/<int:table_number>/', views.table_order, name='table_order'),
]
