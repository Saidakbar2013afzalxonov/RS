import io
from datetime import timedelta

import qrcode
from django.core.files.base import ContentFile
from django.db.models import Avg, Count, Q, Sum
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import User
from orders.models import Order, Review

from .forms import RestaurantForm, TableForm
from .models import Restaurant, RestaurantStaff, Table


def restaurant_list(request):
    if request.user.is_authenticated:
        if request.user.is_restaurant_admin:
            return redirect('restaurants:admin_dashboard')
        if request.user.is_chef:
            return redirect('restaurants:chef_dashboard')

    restaurants = Restaurant.objects.filter(is_active=True).annotate(
        menu_count=Count('categories__items', distinct=True),
    )
    city = request.GET.get('city')
    search = request.GET.get('q')
    if city:
        restaurants = restaurants.filter(city__icontains=city)
    if search:
        restaurants = restaurants.filter(
            Q(name__icontains=search) | Q(description__icontains=search) | Q(city__icontains=search)
        )
    cities = Restaurant.objects.filter(is_active=True).values_list('city', flat=True).distinct()
    return render(request, 'restaurants/list.html', {
        'restaurants': restaurants,
        'cities': cities,
        'current_city': city,
        'search': search or '',
    })


def restaurant_detail(request, slug):
    restaurant = get_object_or_404(Restaurant, slug=slug, is_active=True)
    categories = restaurant.categories.filter(is_active=True).prefetch_related('items')
    popular_items = restaurant.categories.filter(is_active=True).values_list('items', flat=False)
    from menu.models import MenuItem
    popular = MenuItem.objects.filter(
        category__restaurant=restaurant, is_available=True, is_popular=True
    )[:6]
    reviews = restaurant.reviews.select_related('customer')[:5]
    tables = restaurant.tables.filter(is_active=True)
    return render(request, 'restaurants/detail.html', {
        'restaurant': restaurant,
        'categories': categories,
        'popular_items': popular,
        'reviews': reviews,
        'tables': tables,
    })


def table_order(request, slug, table_number):
    restaurant = get_object_or_404(Restaurant, slug=slug, is_active=True)
    table = get_object_or_404(Table, restaurant=restaurant, number=table_number, is_active=True)
    request.session['table_id'] = table.id
    request.session['restaurant_slug'] = slug
    return redirect('menu:restaurant_menu', slug=slug)


@login_required
def admin_dashboard(request):
    if not request.user.is_restaurant_admin:
        messages.error(request, 'Bu sahifa faqat restoran direktorlari uchun.')
        return redirect('core:home')
    restaurants = request.user.owned_restaurants.all()
    if not restaurants.exists():
        return redirect('restaurants:create')
    restaurant = restaurants.first()
    # localdate ishlatish -> har kuni 00:00 da avtomatik yangi kun statistikasi boshlanadi
    today = timezone.localdate()
    orders_today = Order.objects.filter(restaurant=restaurant, created_at__date=today)
    stats = {
        'total_orders': orders_today.count(),
        'revenue': orders_today.filter(status__in=['completed', 'delivered']).aggregate(
            total=Sum('total')
        )['total'] or 0,
        'pending': orders_today.filter(status='pending').count(),
        'preparing': orders_today.filter(status='preparing').count(),
    }
    recent_orders = restaurant.orders.all()[:10]
    week_start = today - timedelta(days=6)
    week_orders = Order.objects.filter(
        restaurant=restaurant,
        created_at__date__range=(week_start, today),
    )

    weekly_summary = {
        'orders': week_orders.count(),
        'revenue': week_orders.filter(status__in=['completed', 'delivered']).aggregate(total=Sum('total'))['total'] or 0,
        'avg_check': 0,
    }
    if weekly_summary['orders'] > 0:
        weekly_summary['avg_check'] = weekly_summary['revenue'] / weekly_summary['orders']

    weekly_points = []
    for i in range(7):
        day = week_start + timedelta(days=i)
        day_orders = week_orders.filter(created_at__date=day)
        day_revenue = day_orders.filter(status__in=['completed', 'delivered']).aggregate(total=Sum('total'))['total'] or 0
        weekly_points.append({
            'day': day.strftime('%a'),
            'orders': day_orders.count(),
            'revenue': float(day_revenue),
        })

    return render(request, 'restaurants/admin_dashboard.html', {
        'restaurant': restaurant,
        'stats': stats,
        'recent_orders': recent_orders,
        'weekly_summary': weekly_summary,
        'weekly_points': weekly_points,
    })


@login_required
def create_restaurant(request):
    if not request.user.is_restaurant_admin:
        return redirect('core:home')
    if request.user.owned_restaurants.exists():
        return redirect('restaurants:admin_dashboard')
    if request.method == 'POST':
        form = RestaurantForm(request.POST, request.FILES)
        if form.is_valid():
            restaurant = form.save(commit=False)
            restaurant.owner = request.user
            restaurant.save()
            messages.success(request, 'Restoraningiz muvaffaqiyatli yaratildi!')
            return redirect('restaurants:admin_dashboard')
    else:
        form = RestaurantForm()
    return render(request, 'restaurants/create.html', {'form': form})


@login_required
def edit_restaurant(request):
    restaurant = Restaurant.objects.filter(owner=request.user).first()
    if not restaurant:
        messages.warning(request, 'Avval restoran yarating!')
        return redirect('restaurants:create')
    if request.method == 'POST':
        form = RestaurantForm(request.POST, request.FILES, instance=restaurant)
        if form.is_valid():
            form.save()
            messages.success(request, 'Restoran ma\'lumotlari yangilandi.')
            return redirect('restaurants:admin_dashboard')
    else:
        form = RestaurantForm(instance=restaurant)
    return render(request, 'restaurants/edit.html', {'form': form, 'restaurant': restaurant})


@login_required
def manage_tables(request):
    restaurant = Restaurant.objects.filter(owner=request.user).first()
    if not restaurant:
        messages.warning(request, 'Avval restoran yarating!')
        return redirect('restaurants:create')
    if request.method == 'POST':
        form = TableForm(request.POST)
        if form.is_valid():
            table = form.save(commit=False)
            table.restaurant = restaurant
            table.is_active = True
            table.save()
            try:
                _generate_qr(table, request)
            except Exception:
                pass
            messages.success(request, f'Stol #{table.number} qo\'shildi.')
            return redirect('restaurants:manage_tables')
    else:
        form = TableForm()
    tables = restaurant.tables.all()
    return render(request, 'restaurants/tables.html', {
        'restaurant': restaurant,
        'form': form,
        'tables': tables,
    })


@login_required
def manage_staff(request):
    restaurant = Restaurant.objects.filter(owner=request.user).first()
    if not restaurant:
        messages.warning(request, 'Avval restoran yarating!')
        return redirect('restaurants:create')
    if request.method == 'POST':
        username = request.POST.get('username')
        try:
            chef = User.objects.get(username=username, role=User.Role.CHEF)
            RestaurantStaff.objects.get_or_create(restaurant=restaurant, user=chef)
            messages.success(request, f'{chef.username} oshpaz sifatida qo\'shildi.')
        except User.DoesNotExist:
            messages.error(request, 'Oshpaz topilmadi. Avval oshpaz ro\'yxatdan o\'tsin.')
        return redirect('restaurants:manage_staff')
    staff = restaurant.staff.select_related('user').all()
    return render(request, 'restaurants/staff.html', {
        'restaurant': restaurant,
        'staff': staff,
    })


@login_required
def analytics(request):
    restaurant = Restaurant.objects.filter(owner=request.user).first()
    if not restaurant:
        messages.warning(request, 'Avval restoran yarating!')
        return redirect('restaurants:create')
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    daily_revenue = []
    for i in range(7):
        day = week_ago + timedelta(days=i)
        rev = Order.objects.filter(
            restaurant=restaurant,
            created_at__date=day,
            status__in=['completed', 'delivered'],
        ).aggregate(total=Sum('total'))['total'] or 0
        daily_revenue.append({'date': day.strftime('%d.%m'), 'revenue': float(rev)})
    top_items = Order.objects.filter(
        restaurant=restaurant,
        status__in=['completed', 'delivered'],
    ).values('items__menu_item__name').annotate(
        count=Count('items__menu_item'),
    ).order_by('-count')[:5]
    avg_rating = Review.objects.filter(restaurant=restaurant).aggregate(avg=Avg('rating'))['avg'] or 0
    return render(request, 'restaurants/analytics.html', {
        'restaurant': restaurant,
        'daily_revenue': daily_revenue,
        'top_items': top_items,
        'avg_rating': round(avg_rating, 1),
    })


def _generate_qr(table, request):
    url = request.build_absolute_uri(
        f'/restaurants/{table.restaurant.slug}/table/{table.number}/'
    )
    qr = qrcode.make(url)
    buffer = io.BytesIO()
    qr.save(buffer, format='PNG')
    table.qr_code.save(f'table_{table.number}.png', ContentFile(buffer.getvalue()), save=True)


@login_required
def chef_dashboard(request):
    if not request.user.is_chef:
        messages.error(request, 'Bu sahifa faqat oshpazlar uchun.')
        return redirect('core:home')
    staff = request.user.staff_positions.filter(is_active=True).select_related('restaurant').first()
    if not staff:
        return render(request, 'restaurants/chef_no_restaurant.html')
    restaurant = staff.restaurant
    # Oshpaz buyurtma bosqichiga qarab buyurtmani ko'rishi kerak:
    # - customer hali admin tasdiqlamagan bo'lsa ham (pending)
    # - admin tasdiqlagan bo'lsa (confirmed/preparing/ready)
    view_filter = request.GET.get('view', 'active')
    chef_base_qs = restaurant.orders.prefetch_related('items__menu_item', 'table')
    if view_filter == 'ready':
        active_orders = chef_base_qs.filter(status='ready')
    elif view_filter == 'done':
        active_orders = chef_base_qs.filter(status__in=['completed', 'delivered'])[:30]
    else:
        active_orders = chef_base_qs.filter(status__in=['pending', 'confirmed', 'preparing', 'ready'])

    today = timezone.localdate()
    today_orders = restaurant.orders.filter(created_at__date=today)
    chef_stats = {
        'today_total': today_orders.count(),
        'active_total': restaurant.orders.filter(status__in=['pending', 'confirmed', 'preparing', 'ready']).count(),
        'ready_total': restaurant.orders.filter(status='ready').count(),
        'completed_today': today_orders.filter(status='completed').count(),
    }
    return render(request, 'restaurants/chef_dashboard.html', {
        'restaurant': restaurant,
        'active_orders': active_orders,
        'chef_stats': chef_stats,
        'view_filter': view_filter,
    })


ITEM_STATUS_ORDER = ['pending', 'preparing', 'ready', 'served']
ORDER_STATUS_ORDER = ['pending', 'confirmed', 'preparing', 'ready', 'delivered', 'completed']


@login_required
def chef_update_item(request, item_id):
    from orders.models import OrderItem
    item = get_object_or_404(OrderItem, pk=item_id)
    staff = request.user.staff_positions.filter(restaurant=item.order.restaurant, is_active=True).first()
    if not staff and not request.user.is_restaurant_admin:
        return JsonResponse({'error': 'Ruxsat yo\'q'}, status=403)
    new_status = request.POST.get('status')
    current_idx = ITEM_STATUS_ORDER.index(item.status) if item.status in ITEM_STATUS_ORDER else -1
    new_idx = ITEM_STATUS_ORDER.index(new_status) if new_status in ITEM_STATUS_ORDER else -1
    if new_idx > current_idx:
        item.status = new_status
        item.save()
        order = item.order
        items = order.items.all()
        if all(i.status in ['ready', 'served'] for i in items):
            order.status = Order.Status.READY
            order.save()
        elif any(i.status == 'preparing' for i in items):
            order.status = Order.Status.PREPARING
            order.save()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': item.status})
    return redirect('restaurants:chef_dashboard')


@login_required
def chef_update_order(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    staff = request.user.staff_positions.filter(restaurant=order.restaurant, is_active=True).first()
    if not staff and order.restaurant.owner != request.user:
        return JsonResponse({'error': 'Ruxsat yo\'q'}, status=403)
    new_status = request.POST.get('status')
    current_idx = ORDER_STATUS_ORDER.index(order.status) if order.status in ORDER_STATUS_ORDER else -1
    new_idx = ORDER_STATUS_ORDER.index(new_status) if new_status in ORDER_STATUS_ORDER else -1
    if new_idx > current_idx:
        order.status = new_status
        if new_status == 'completed':
            order.completed_at = timezone.now()
        order.save()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': order.status})
    return redirect('restaurants:chef_dashboard')
