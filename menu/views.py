from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from orders.cart import Cart
from orders.models import Favorite
from restaurants.models import Restaurant

from .forms import CategoryForm, MenuItemForm, PromotionForm
from .models import Category, MenuItem


def restaurant_menu(request, slug):
    restaurant = get_object_or_404(Restaurant, slug=slug, is_active=True)

    # Admin o'z restorani menyusini boshqarish panelidan ko'radi
    if request.user.is_authenticated and request.user.is_restaurant_admin:
        if restaurant.owner == request.user:
            return redirect('menu:manage')

    cart = Cart(request)
    cart_slug = request.session.get('restaurant_slug', '')
    if cart_slug and cart_slug != slug and len(cart) > 0:
        if request.user.is_authenticated and request.user.is_customer:
            messages.info(
                request,
                f'⚠️ Savatchangiz boshqa restorandan. Yangi restorandan buyurtma bersangiz, savatcha tozalanadi.',
            )

    categories = restaurant.categories.filter(is_active=True).prefetch_related('items')
    search = request.GET.get('q', '')
    tag = request.GET.get('tag', '')
    items = MenuItem.objects.filter(
        category__restaurant=restaurant,
        category__is_active=True,
        is_available=True,
    )
    if search:
        items = items.filter(Q(name__icontains=search) | Q(description__icontains=search))
    if tag:
        items = items.filter(diet_tags__icontains=tag)

    favorite_ids = []
    can_order = True
    if request.user.is_authenticated:
        if request.user.is_restaurant_admin or request.user.is_chef:
            can_order = False
        elif request.user.is_customer:
            favorite_ids = list(
                Favorite.objects.filter(
                    customer=request.user,
                    menu_item__category__restaurant=restaurant,
                ).values_list('menu_item_id', flat=True)
            )

    return render(request, 'menu/restaurant_menu.html', {
        'restaurant': restaurant,
        'categories': categories,
        'search': search,
        'tag': tag,
        'filtered_items': items if (search or tag) else None,
        'favorite_ids': favorite_ids,
        'can_order': can_order,
    })


@login_required
def manage_menu(request):
    restaurant = Restaurant.objects.filter(owner=request.user).first()
    if not restaurant:
        messages.warning(request, 'Avval restoran yarating!')
        return redirect('restaurants:create')
    categories = restaurant.categories.all().prefetch_related('items')
    return render(request, 'menu/manage.html', {
        'restaurant': restaurant,
        'categories': categories,
    })


@login_required
def add_category(request):
    restaurant = Restaurant.objects.filter(owner=request.user).first()
    if not restaurant:
        messages.warning(request, 'Avval restoran yarating!')
        return redirect('restaurants:create')
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES)
        if form.is_valid():
            cat = form.save(commit=False)
            cat.restaurant = restaurant
            cat.save()
            messages.success(request, 'Kategoriya qo\'shildi.')
            return redirect('menu:manage')
    else:
        form = CategoryForm()
    return render(request, 'menu/category_form.html', {'form': form, 'restaurant': restaurant})


@login_required
def edit_category(request, pk):
    category = get_object_or_404(Category, pk=pk, restaurant__owner=request.user)
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, 'Kategoriya yangilandi.')
            return redirect('menu:manage')
    else:
        form = CategoryForm(instance=category)
    return render(request, 'menu/category_form.html', {'form': form, 'restaurant': category.restaurant})


@login_required
def add_item(request):
    restaurant = Restaurant.objects.filter(owner=request.user).first()
    if not restaurant:
        messages.warning(request, 'Avval restoran yarating!')
        return redirect('restaurants:create')
    if request.method == 'POST':
        form = MenuItemForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Taom qo\'shildi.')
            return redirect('menu:manage')
    else:
        form = MenuItemForm()
        form.fields['category'].queryset = restaurant.categories.all()
    return render(request, 'menu/item_form.html', {'form': form, 'restaurant': restaurant})


@login_required
def edit_item(request, pk):
    item = get_object_or_404(MenuItem, pk=pk, category__restaurant__owner=request.user)
    if request.method == 'POST':
        form = MenuItemForm(request.POST, request.FILES, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, 'Taom yangilandi.')
            return redirect('menu:manage')
    else:
        form = MenuItemForm(instance=item)
        form.fields['category'].queryset = item.category.restaurant.categories.all()
    return render(request, 'menu/item_form.html', {'form': form, 'restaurant': item.category.restaurant})


@login_required
def toggle_item(request, pk):
    item = get_object_or_404(MenuItem, pk=pk, category__restaurant__owner=request.user)
    item.is_available = not item.is_available
    item.save()
    messages.success(request, f'{item.name} {"mavjud" if item.is_available else "mavjud emas"}.')
    return redirect('menu:manage')


@login_required
def manage_promotions(request):
    restaurant = Restaurant.objects.filter(owner=request.user).first()
    if not restaurant:
        messages.warning(request, 'Avval restoran yarating!')
        return redirect('restaurants:create')
    if request.method == 'POST':
        form = PromotionForm(request.POST)
        if form.is_valid():
            promo = form.save(commit=False)
            promo.restaurant = restaurant
            promo.save()
            messages.success(request, 'Aksiya qo\'shildi.')
            return redirect('menu:promotions')
    else:
        form = PromotionForm()
    promotions = restaurant.promotions.all()
    return render(request, 'menu/promotions.html', {
        'restaurant': restaurant,
        'form': form,
        'promotions': promotions,
    })


@login_required
@require_POST
def toggle_favorite(request, pk):
    if not request.user.is_customer:
        return JsonResponse({'error': 'Faqat mijozlar uchun'}, status=403)
    item = get_object_or_404(MenuItem, pk=pk)
    fav, created = Favorite.objects.get_or_create(customer=request.user, menu_item=item)
    if not created:
        fav.delete()
        is_fav = False
    else:
        is_fav = True
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'is_favorite': is_fav})
    return redirect('menu:restaurant_menu', slug=item.category.restaurant.slug)
