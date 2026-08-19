from django.shortcuts import redirect, render

from orders.models import Notification
from restaurants.models import Restaurant


def home(request):
    if request.user.is_authenticated:
        if request.user.is_restaurant_admin:
            if request.user.owned_restaurants.exists():
                return redirect('restaurants:admin_dashboard')
            return redirect('restaurants:create')
        if request.user.is_chef:
            return redirect('restaurants:chef_dashboard')

    featured = Restaurant.objects.filter(is_active=True, is_featured=True)[:3]
    restaurants = Restaurant.objects.filter(is_active=True).order_by('-average_rating')[:6]
    return render(request, 'core/home.html', {
        'featured': featured,
        'restaurants': restaurants,
    })


def dashboard(request):
    if not request.user.is_authenticated:
        return redirect('accounts:login')
    if request.user.is_restaurant_admin:
        if request.user.owned_restaurants.exists():
            return redirect('restaurants:admin_dashboard')
        return redirect('restaurants:create')
    if request.user.is_chef:
        return redirect('restaurants:chef_dashboard')
    return redirect('restaurants:list')


def about(request):
    return render(request, 'core/about.html')


def notifications_mark_read(request, pk):
    if request.user.is_authenticated:
        Notification.objects.filter(pk=pk, user=request.user).update(is_read=True)
    return redirect(request.META.get('HTTP_REFERER', '/'))


def notifications_mark_all_read(request):
    if request.user.is_authenticated:
        request.user.notifications.filter(is_read=False).update(is_read=True)
    return redirect(request.META.get('HTTP_REFERER', '/'))
