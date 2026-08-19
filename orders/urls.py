from django.urls import path

from . import views

app_name = 'orders'

urlpatterns = [
    path('cart/<slug:slug>/', views.cart_detail, name='cart'),
    path('checkout/<slug:slug>/', views.checkout, name='checkout'),
    path('track/<str:order_number>/', views.track_order, name='track'),
    path('history/', views.order_history, name='history'),
    path('admin/', views.admin_orders, name='admin_orders'),
    path('review/<slug:slug>/', views.add_review, name='review'),
    path('reserve/<slug:slug>/', views.make_reservation, name='reservation'),
    path('favorites/', views.favorites_list, name='favorites'),
    path('cart-count/', views.cart_count, name='cart_count'),
    path('notifications/', views.notifications_list, name='notifications'),
    path('notifications/delete/<int:notif_id>/', views.notification_delete, name='notification_delete'),
    path('notifications/clear-old/', views.notifications_clear_old, name='notifications_clear_old'),
]
