from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from menu.models import Category, MenuItem, Promotion
from orders.models import Order, OrderItem, Review
from restaurants.models import Restaurant, RestaurantStaff, Table


class Command(BaseCommand):
    help = 'Demo ma\'lumotlarni yuklash'

    def handle(self, *args, **options):
        if Restaurant.objects.exists():
            self.stdout.write('Ma\'lumotlar allaqachon mavjud.')
            return

        admin1 = User.objects.create_user(
            username='director1', password='demo1234', email='director@rs.uz',
            first_name='Alisher', last_name='Karimov', role=User.Role.ADMIN,
        )
        admin2 = User.objects.create_user(
            username='director2', password='demo1234', email='director2@rs.uz',
            first_name='Dilnoza', last_name='Rahimova', role=User.Role.ADMIN,
        )
        chef1 = User.objects.create_user(
            username='oshpaz1', password='demo1234', email='chef@rs.uz',
            first_name='Bobur', last_name='Toshmatov', role=User.Role.CHEF,
        )
        chef2 = User.objects.create_user(
            username='oshpaz2', password='demo1234', email='chef2@rs.uz',
            first_name='Sardor', last_name='Aliyev', role=User.Role.CHEF,
        )
        customer = User.objects.create_user(
            username='mijoz1', password='demo1234', email='customer@rs.uz',
            first_name='Aziza', last_name='Yusupova', role=User.Role.CUSTOMER, phone='+998901234567',
        )
        User.objects.create_superuser('admin', 'admin@rs.uz', 'admin1234')

        r1 = Restaurant.objects.create(
            owner=admin1, name='Osh Saroyi', slug='osh-saroyi',
            description='An\'anaviy o\'zbek taomlari — eng sifatli ingredientlar bilan.',
            address='Amir Temur ko\'chasi 45', city='Toshkent', phone='+998712345678',
            email='info@oshsaroyi.uz', theme_color='#E85D04', is_featured=True,
            opening_time='10:00', closing_time='23:00',
        )
        r2 = Restaurant.objects.create(
            owner=admin2, name='Pizza House', slug='pizza-house',
            description='Italyan va amerika pizzalari, pastalar va salatlar.',
            address='Navoiy ko\'chasi 12', city='Toshkent', phone='+998712345679',
            email='info@pizzahouse.uz', theme_color='#DC2F02', is_featured=True,
            opening_time='11:00', closing_time='00:00',
        )

        RestaurantStaff.objects.create(restaurant=r1, user=chef1)
        RestaurantStaff.objects.create(restaurant=r2, user=chef2)

        for i in range(1, 6):
            Table.objects.create(restaurant=r1, number=i, seats=4)
            Table.objects.create(restaurant=r2, number=i, seats=2 if i <= 3 else 4)

        cat1 = Category.objects.create(restaurant=r1, name='Sho\'rvlar', sort_order=1)
        cat2 = Category.objects.create(restaurant=r1, name='Asosiy taomlar', sort_order=2)
        cat3 = Category.objects.create(restaurant=r1, name='Salatlar', sort_order=3)
        cat4 = Category.objects.create(restaurant=r1, name='Ichimliklar', sort_order=4)

        items_r1 = [
            (cat1, 'Mastava', 'Go\'shtli guruch sho\'rvasi', 35000, True, 20),
            (cat1, 'Shurva', 'An\'anaviy o\'zbek sho\'rvsi', 32000, False, 25),
            (cat2, 'Osh', 'To\'y oshi — sabzi, go\'sht, ziravorlar', 45000, True, 30),
            (cat2, 'Lag\'mon', 'Qo\'lda kesilgan lag\'mon', 38000, True, 25),
            (cat2, 'Manti', '6 dona — qo\'y go\'shtli', 40000, False, 35),
            (cat2, 'Somsa', '3 dona — pishloqli', 25000, False, 15),
            (cat3, 'Achichuk', 'Pomidor, piyoz salati', 15000, False, 5),
            (cat3, 'Olivye', 'Klassik olivye salati', 22000, False, 10),
            (cat4, 'Kompot', 'Mevva kompoti', 8000, False, 2),
            (cat4, 'Choy', 'Ko\'k yoki qora choy', 5000, False, 5),
        ]
        for cat, name, desc, price, popular, prep in items_r1:
            MenuItem.objects.create(
                category=cat, name=name, description=desc, price=Decimal(price),
                is_popular=popular, prep_time=prep,
                diet_tags='halal' if 'salat' not in name.lower() else 'vegetarian, halal',
            )

        pcat1 = Category.objects.create(restaurant=r2, name='Pizzalar', sort_order=1)
        pcat2 = Category.objects.create(restaurant=r2, name='Pastalar', sort_order=2)
        pcat3 = Category.objects.create(restaurant=r2, name='Salatlar', sort_order=3)

        for name, desc, price in [
            ('Margarita', 'Pomidor, mozzarella, basil', 55000),
            ('Pepperoni', 'Pepperoni, pishloq', 65000),
            ('Quattro Formaggi', '4 xil pishloq', 70000),
        ]:
            MenuItem.objects.create(category=pcat1, name=name, description=desc, price=Decimal(price), is_popular=True, prep_time=20)

        MenuItem.objects.create(category=pcat2, name='Karbonara', description='Bekon, tuxum, parmesan', price=Decimal(48000), prep_time=18)
        MenuItem.objects.create(category=pcat3, name='Sezar', description='Klassik Sezar salati', price=Decimal(35000), prep_time=10, diet_tags='vegetarian')

        now = timezone.now()
        Promotion.objects.create(
            restaurant=r1, code='OSH10', description='10% chegirma',
            discount_percent=10, valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=30),
        )

        order = Order.objects.create(
            restaurant=r1, customer=customer, status=Order.Status.COMPLETED,
            order_type=Order.OrderType.DINE_IN, customer_name='Aziza Yusupova',
            subtotal=Decimal(80000), total=Decimal(80000),
        )
        osh = MenuItem.objects.get(name='Osh')
        OrderItem.objects.create(order=order, menu_item=osh, quantity=1, unit_price=osh.price, status='served')
        mastava = MenuItem.objects.get(name='Mastava')
        OrderItem.objects.create(order=order, menu_item=mastava, quantity=1, unit_price=mastava.price, status='served')

        Review.objects.create(restaurant=r1, customer=customer, order=order, rating=5, comment='Juda mazali osh! Xizmat a\'lo darajada.')

        r1.average_rating = 5.0
        r1.total_reviews = 1
        r1.save()

        self.stdout.write(self.style.SUCCESS('Demo ma\'lumotlar yuklandi!'))
        self.stdout.write('Direktor: director1 / demo1234')
        self.stdout.write('Oshpaz: oshpaz1 / demo1234')
        self.stdout.write('Mijoz: mijoz1 / demo1234')
        self.stdout.write('Superadmin: admin / admin1234')
