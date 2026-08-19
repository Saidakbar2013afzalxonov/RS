from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Avg
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import customer_only
from menu.models import MenuItem, Promotion
from orders.models import Notification, Order, OrderItem, Reservation, Review
from restaurants.models import Restaurant, Table

from .cart import Cart
from .forms import CheckoutForm, ReservationForm, ReviewForm


def _deny_staff_ordering(request):
    """Admin va oshpaz buyurtma bera olmaydi."""
    if request.user.is_authenticated:
        if request.user.is_restaurant_admin:
            messages.warning(request, 'Direktor sifatida buyurtma bera olmaysiz.')
            return redirect('restaurants:admin_dashboard')
        if request.user.is_chef:
            messages.warning(request, 'Oshpaz sifatida buyurtma bera olmaysiz.')
            return redirect('restaurants:chef_dashboard')
    return None


def cart_detail(request, slug):
    denied = _deny_staff_ordering(request)
    if denied:
        return denied

    restaurant = get_object_or_404(Restaurant, slug=slug, is_active=True)
    cart = Cart(request)

    # Boshqa restoran savatchasi — to'g'ri restoranga yo'naltirish
    cart_slug = request.session.get('restaurant_slug', '')
    if cart_slug and cart_slug != slug and len(cart) > 0:
        messages.warning(
            request,
            f'Savatchangiz boshqa restoranda. Avval u yerdagi buyurtmani yakunlang.',
        )
        return redirect('orders:cart', slug=cart_slug)

    if request.method == 'POST':
        action = request.POST.get('action')
        item_id = request.POST.get('item_id')
        if action == 'add' and item_id:
            item = get_object_or_404(MenuItem, pk=item_id, is_available=True)
            if item.category.restaurant.slug != slug:
                messages.error(request, 'Bu taom boshqa restoranga tegishli.')
                return redirect('menu:restaurant_menu', slug=slug)

            old_slug = request.session.get('restaurant_slug', '')
            if old_slug and old_slug != slug and len(cart) > 0:
                messages.info(request, 'Boshqa restoran savatchasi tozalandi.')

            quantity = int(request.POST.get('quantity', 1))
            notes = request.POST.get('notes', '')
            cart.add(item, quantity, notes)
            request.session['restaurant_slug'] = slug
            messages.success(request, f'{item.name} savatchaga qo\'shildi.')
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'cart_count': len(cart), 'message': 'Qo\'shildi'})
            return redirect('orders:cart', slug=slug)
        elif action == 'update' and item_id:
            quantity = int(request.POST.get('quantity', 1))
            cart.update(item_id, quantity)
            return redirect('orders:cart', slug=slug)
        elif action == 'remove' and item_id:
            cart.remove(item_id)
            if len(cart) == 0:
                request.session.pop('restaurant_slug', None)
            messages.info(request, 'Mahsulot olib tashlandi.')
            return redirect('orders:cart', slug=slug)
        elif action == 'clear':
            cart.clear()
            messages.info(request, 'Savatcha tozalandi.')
            return redirect('menu:restaurant_menu', slug=slug)

    return render(request, 'orders/cart.html', {
        'restaurant': restaurant,
        'cart': cart,
    })


@login_required
@customer_only
def checkout(request, slug):
    restaurant = get_object_or_404(Restaurant, slug=slug, is_active=True)
    cart = Cart(request)

    if not cart.validate_restaurant(slug):
        messages.error(request, 'Savatchangiz bu restoranga tegishli emas.')
        cart_slug = request.session.get('restaurant_slug', slug)
        return redirect('orders:cart', slug=cart_slug)

    if len(cart) == 0:
        messages.warning(request, 'Savatchangiz bo\'sh.')
        return redirect('menu:restaurant_menu', slug=slug)

    table = None
    table_id = request.session.get('table_id')
    if table_id:
        table = Table.objects.filter(pk=table_id, restaurant=restaurant).first()

    if request.method == 'POST':
        form = CheckoutForm(request.POST, restaurant=restaurant, table_from_qr=table)
        if form.is_valid():
            table_number = form.cleaned_data.get('table_number')
            order_table = table
            if not order_table and table_number:
                order_table = Table.objects.filter(
                    restaurant=restaurant, number=table_number, is_active=True
                ).first()

            order = Order(
                restaurant=restaurant,
                customer=request.user,
                table=order_table,
                order_type=form.cleaned_data['order_type'],
                customer_name=form.cleaned_data['customer_name'] or request.user.get_full_name(),
                customer_phone=form.cleaned_data['customer_phone'] or request.user.phone,
                delivery_address=form.cleaned_data['delivery_address'],
                notes=form.cleaned_data['notes'],
                status=Order.Status.PENDING,
            )
            promo_code = form.cleaned_data.get('promo_code')
            if promo_code:
                promo = Promotion.objects.filter(
                    restaurant=restaurant, code__iexact=promo_code, is_active=True
                ).first()
                if promo and promo.is_valid:
                    order.promotion = promo
                elif promo_code:
                    messages.warning(request, 'Promo kod yaroqsiz yoki muddati tugagan.')

            order.save()

            max_prep = 0
            for cart_item in cart:
                item = cart_item['item']
                OrderItem.objects.create(
                    order=order,
                    menu_item=item,
                    quantity=cart_item['quantity'],
                    unit_price=cart_item['price'],
                    notes=cart_item.get('notes', ''),
                )
                max_prep = max(max_prep, item.prep_time)

            order.recalculate_total()
            if order.promotion:
                discount = order.subtotal * Decimal(order.promotion.discount_percent) / 100
                order.discount = discount
                order.total = order.subtotal - discount
                order.promotion.used_count += 1
                order.promotion.save()
                order.save()

            order.estimated_time = max_prep + 5
            order.save()

            _notify_staff(order)
            cart.clear()
            request.session.pop('table_id', None)
            messages.success(request, f'Buyurtma #{order.order_number} qabul qilindi!')
            return redirect('orders:track', order_number=order.order_number)
    else:
        initial = {
            'order_type': Order.OrderType.DINE_IN if table else Order.OrderType.TAKEAWAY,
            'customer_name': request.user.get_full_name(),
            'customer_phone': request.user.phone,
        }
        if table:
            initial['table_number'] = table.number
        form = CheckoutForm(initial=initial, restaurant=restaurant, table_from_qr=table)

    tables_qs = restaurant.tables.filter(is_active=True)

    return render(request, 'orders/checkout.html', {
        'restaurant': restaurant,
        'cart': cart,
        'form': form,
        'table': table,
        'available_tables': list(tables_qs.values_list('number', flat=True)),
        'available_tables_full': tables_qs,
    })


def track_order(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    return render(request, 'orders/track.html', {'order': order})


@login_required
@customer_only
def order_history(request):
    orders = request.user.orders.select_related('restaurant').prefetch_related('items__menu_item')
    return render(request, 'orders/history.html', {'orders': orders})


@login_required
def admin_orders(request):
    restaurant = Restaurant.objects.filter(owner=request.user).first()
    if not restaurant:
        messages.warning(request, 'Avval restoran yarating!')
        return redirect('restaurants:create')
    status_filter = request.GET.get('status', '')
    orders = restaurant.orders.all().prefetch_related('items__menu_item', 'customer')
    if status_filter:
        orders = orders.filter(status=status_filter)
    STATUS_ORDER = ['pending', 'confirmed', 'preparing', 'ready', 'delivered', 'completed']

    if request.method == 'POST':
        order_id = request.POST.get('order_id')
        new_status = request.POST.get('status')
        order = get_object_or_404(Order, pk=order_id, restaurant=restaurant)
        current_idx = STATUS_ORDER.index(order.status) if order.status in STATUS_ORDER else -1
        new_idx = STATUS_ORDER.index(new_status) if new_status in STATUS_ORDER else -1
        # Bekor qilish har doim ruxsat, lekin boshqalar faqat oldinga
        if new_status == 'cancelled' or (new_idx > current_idx):
            order.status = new_status
            if new_status == 'completed':
                from django.utils import timezone
                order.completed_at = timezone.now()
            order.save()
            if order.customer:
                Notification.objects.create(
                    user=order.customer,
                    title='Buyurtma yangilandi',
                    message=f'#{order.order_number} buyurtma holati: {order.get_status_display()}',
                    link=f'/orders/track/{order.order_number}/',
                )
            messages.success(request, f'Buyurtma #{order.order_number} yangilandi.')
        else:
            messages.warning(request, 'Status orqaga qaytarib bo\'lmaydi.')
        return redirect('orders:admin_orders')
    return render(request, 'orders/admin_orders.html', {
        'restaurant': restaurant,
        'orders': orders,
        'status_filter': status_filter,
        'statuses': Order.Status.choices,
    })


@login_required
@customer_only
def add_review(request, slug):
    restaurant = get_object_or_404(Restaurant, slug=slug, is_active=True)
    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.restaurant = restaurant
            review.customer = request.user
            review.save()
            avg = Review.objects.filter(restaurant=restaurant).aggregate(avg=Avg('rating'))['avg']
            restaurant.average_rating = avg or 0
            restaurant.total_reviews = restaurant.reviews.count()
            restaurant.save()
            messages.success(request, 'Sharh qo\'shildi. Rahmat!')
            return redirect('restaurants:detail', slug=slug)
    else:
        form = ReviewForm()
    return render(request, 'orders/review.html', {'form': form, 'restaurant': restaurant})


@login_required
@customer_only
def make_reservation(request, slug):
    restaurant = get_object_or_404(Restaurant, slug=slug, is_active=True)
    if request.method == 'POST':
        form = ReservationForm(request.POST)
        if form.is_valid():
            reservation = form.save(commit=False)
            reservation.restaurant = restaurant
            reservation.customer = request.user
            reservation.save()
            customer_name = request.user.get_full_name() or request.user.username
            Notification.objects.create(
                user=restaurant.owner,
                title='📅 Yangi bron so\'rovi',
                message=f'{customer_name} — {reservation.date.strftime("%d.%m.%Y")} kuni {reservation.time.strftime("%H:%M")}da {reservation.guests} kishi uchun bron qildi.{" Izoh: " + reservation.special_requests if reservation.special_requests else ""}',
                link='/orders/notifications/',
            )
            messages.success(request, 'Bron muvaffaqiyatli qabul qilindi! Admin tez orada javob beradi.')
            return redirect('restaurants:detail', slug=slug)
    else:
        form = ReservationForm()
    return render(request, 'orders/reservation.html', {'form': form, 'restaurant': restaurant})


@login_required
@customer_only
def favorites_list(request):
    from orders.models import Favorite
    favorites = Favorite.objects.filter(customer=request.user).select_related('menu_item__category__restaurant')
    return render(request, 'orders/favorites.html', {'favorites': favorites})


@login_required
@require_POST
def cart_count(request):
    cart = Cart(request)
    return JsonResponse({'count': len(cart)})


@login_required
def notifications_list(request):
    notifs = request.user.notifications.all()
    # Barchasini o'qilgan deb belgilash
    request.user.notifications.filter(is_read=False).update(is_read=True)
    read_count = request.user.notifications.filter(is_read=True).count()

    # Admin: bron so'rovlariga javob berish
    reservation_id = request.POST.get('reservation_id')
    reply_msg = request.POST.get('reply_message', '').strip()
    if reservation_id and reply_msg and request.method == 'POST':
        from orders.models import Reservation
        try:
            res = Reservation.objects.get(pk=reservation_id, restaurant__owner=request.user)
            Notification.objects.create(
                user=res.customer,
                title='Bron haqida javob',
                message=reply_msg,
                link='/orders/notifications/',
            )
            # Adminning o'z xabarlarida ham nusxasi saqlansin (keyin o'chira olishi uchun)
            Notification.objects.create(
                user=request.user,
                title=f'Yuborilgan javob: {res.customer.username}',
                message=reply_msg,
                link='/orders/notifications/',
            )
            if res.status == 'pending':
                res.status = 'confirmed'
                res.save(update_fields=['status'])
            messages.success(request, 'Javob yuborildi!')
        except Reservation.DoesNotExist:
            messages.error(request, 'Bron topilmadi.')
        return redirect('orders:notifications')

    # Admin uchun kutilayotgan bronlar
    pending_reservations = []
    if request.user.is_restaurant_admin:
        restaurant = Restaurant.objects.filter(owner=request.user).first()
        if restaurant:
            from orders.models import Reservation
            pending_reservations = Reservation.objects.filter(
                restaurant=restaurant, status='pending'
            ).select_related('customer').order_by('-created_at')

    return render(request, 'orders/notifications.html', {
        'notifications': notifs,
        'pending_reservations': pending_reservations,
        'read_count': read_count,
    })


@login_required
@require_POST
def notification_delete(request, notif_id: int):
    notif = get_object_or_404(Notification, pk=notif_id, user=request.user)
    notif.delete()
    messages.success(request, 'Xabar o\'chirildi.')
    return redirect('orders:notifications')


@login_required
@require_POST
def notifications_clear_old(request):
    # Faqat o'qilgan (eski) xabarlarni tozalash
    qs = request.user.notifications.filter(is_read=True)
    deleted = qs.count()
    qs.delete()
    messages.success(request, f'O\'qilgan {deleted} ta xabar o\'chirildi.')
    return redirect('orders:notifications')


def _notify_staff(order):
    Notification.objects.create(
        user=order.restaurant.owner,
        title='Yangi buyurtma!',
        message=f'#{order.order_number} - {order.total:,.0f} so\'m',
        link='/orders/admin/',
    )
    for staff in order.restaurant.staff.filter(is_active=True):
        Notification.objects.create(
            user=staff.user,
            title='Yangi buyurtma!',
            message=f'#{order.order_number} - {order.items.count()} ta mahsulot',
            link='/restaurants/chef/',
        )
