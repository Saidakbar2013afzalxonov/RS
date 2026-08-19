from django.urls import path

from . import views

app_name = 'core'

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('about/', views.about, name='about'),
    path('notifications/<int:pk>/read/', views.notifications_mark_read, name='notification_read'),
    path('notifications/read-all/', views.notifications_mark_all_read, name='notifications_read_all'),
]
