from decimal import Decimal

from django.conf import settings


class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(settings.CART_SESSION_ID)
        if not cart:
            cart = self.session[settings.CART_SESSION_ID] = {}
        self.cart = cart
        self.restaurant_slug = self.session.get('restaurant_slug', '')

    def add(self, item, quantity=1, notes=''):
        item_slug = item.category.restaurant.slug
        current_slug = self.session.get('restaurant_slug', '')

        # Boshqa restoran savatchasi — tozalash
        if current_slug and current_slug != item_slug and self.cart:
            self.clear(keep_slug=False)

        self.session['restaurant_slug'] = item_slug
        item_id = str(item.id)
        if item_id not in self.cart:
            self.cart[item_id] = {
                'quantity': 0,
                'price': str(item.price),
                'notes': notes,
                'name': item.name,
                'restaurant_slug': item_slug,
            }
        self.cart[item_id]['quantity'] += quantity
        if notes:
            self.cart[item_id]['notes'] = notes
        self.save()

    def update(self, item_id, quantity):
        item_id = str(item_id)
        if item_id in self.cart:
            if quantity <= 0:
                del self.cart[item_id]
            else:
                self.cart[item_id]['quantity'] = quantity
            self.save()

    def remove(self, item_id):
        item_id = str(item_id)
        if item_id in self.cart:
            del self.cart[item_id]
            self.save()

    def clear(self, keep_slug=False):
        self.session[settings.CART_SESSION_ID] = {}
        if not keep_slug:
            self.session.pop('restaurant_slug', None)
        self.save()

    def save(self):
        self.session.modified = True

    def validate_restaurant(self, slug):
        """Savatchadagi mahsulotlar shu restoranga tegishlimi tekshirish."""
        if not self.cart:
            return True
        cart_slug = self.session.get('restaurant_slug', '')
        return cart_slug == slug

    def __iter__(self):
        from menu.models import MenuItem
        item_ids = self.cart.keys()
        items = MenuItem.objects.filter(id__in=item_ids).select_related('category__restaurant')
        items_map = {str(i.id): i for i in items}
        cart = self.cart.copy()
        for item_id, data in list(cart.items()):
            item = items_map.get(item_id)
            if not item:
                continue
            data = data.copy()
            data['item'] = item
            data['price'] = Decimal(data['price'])
            data['subtotal'] = data['price'] * data['quantity']
            yield data

    def __len__(self):
        return sum(item['quantity'] for item in self.cart.values())

    @property
    def total(self):
        return sum(
            Decimal(item['price']) * item['quantity']
            for item in self.cart.values()
        )

    def get_items_dict(self):
        return self.cart.copy()
