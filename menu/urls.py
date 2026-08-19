from django.urls import path

from . import views

app_name = 'menu'

urlpatterns = [
    path('manage/', views.manage_menu, name='manage'),
    path('manage/category/add/', views.add_category, name='add_category'),
    path('manage/category/<int:pk>/edit/', views.edit_category, name='edit_category'),
    path('manage/item/add/', views.add_item, name='add_item'),
    path('manage/item/<int:pk>/edit/', views.edit_item, name='edit_item'),
    path('manage/item/<int:pk>/toggle/', views.toggle_item, name='toggle_item'),
    path('manage/promotions/', views.manage_promotions, name='promotions'),
    path('<slug:slug>/', views.restaurant_menu, name='restaurant_menu'),
    path('item/<int:pk>/favorite/', views.toggle_favorite, name='toggle_favorite'),
]
