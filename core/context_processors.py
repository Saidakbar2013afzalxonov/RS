from orders.cart import Cart


def global_context(request):
    cart_count = 0
    if hasattr(request, 'session'):
        cart_count = len(Cart(request))
    notifications = []
    unread_count = 0
    has_restaurant = False
    if request.user.is_authenticated:
        notifications = request.user.notifications.filter(is_read=False)[:5]
        unread_count = request.user.notifications.filter(is_read=False).count()
        if request.user.is_restaurant_admin:
            has_restaurant = request.user.owned_restaurants.exists()
    cart_restaurant_slug = ''
    if hasattr(request, 'session'):
        cart_restaurant_slug = request.session.get('restaurant_slug', '')

    return {
        'cart_count': cart_count,
        'cart_restaurant_slug': cart_restaurant_slug,
        'unread_notifications': unread_count,
        'recent_notifications': notifications,
        'has_restaurant': has_restaurant,
    }
