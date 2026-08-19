from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect


def customer_only(view):
    """Faqat mijozlar uchun — admin va oshpaz kira olmaydi."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        if request.user.is_restaurant_admin:
            messages.warning(request, 'Restoran direktori buyurtma bera olmaydi. Panelingizga o\'ting.')
            return redirect('restaurants:admin_dashboard')
        if request.user.is_chef:
            messages.warning(request, 'Oshpaz buyurtma bera olmaydi. Oshxona paneliga o\'ting.')
            return redirect('restaurants:chef_dashboard')
        return view(request, *args, **kwargs)
    return wrapper


def admin_only(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        if not request.user.is_restaurant_admin:
            messages.error(request, 'Bu sahifa faqat restoran direktorlari uchun.')
            return redirect('core:home')
        return view(request, *args, **kwargs)
    return wrapper


def chef_only(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        if not request.user.is_chef:
            messages.error(request, 'Bu sahifa faqat oshpazlar uchun.')
            return redirect('core:home')
        return view(request, *args, **kwargs)
    return wrapper
