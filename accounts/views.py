from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import redirect, render

from .forms import LoginForm, ProfileForm, RegisterForm


def register_view(request):
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Xush kelibsiz! Hisobingiz muvaffaqiyatli yaratildi.')
            return redirect('core:dashboard')
        messages.error(request, 'Ro\'yxatdan o\'tishda xatolik. Ma\'lumotlarni tekshiring.')
    else:
        form = RegisterForm()
    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            messages.success(request, f'Xush kelibsiz, {form.get_user().first_name or form.get_user().username}!')
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('core:dashboard')
        messages.error(request, 'Login yoki parol noto\'g\'ri.')
    else:
        form = LoginForm()
    return render(request, 'accounts/login.html', {'form': form})


@login_required
def profile_view(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profil muvaffaqiyatli yangilandi.')
            return redirect('accounts:profile')
    else:
        form = ProfileForm(instance=request.user)

    context = {
        'form': form,
        'order_count': 0,
        'favorite_count': 0,
    }
    if request.user.is_customer:
        context['order_count'] = request.user.orders.count()
        context['favorite_count'] = request.user.favorites.count()

    return render(request, 'accounts/profile.html', context)
