from django.db import models

from restaurants.models import Restaurant


class Category(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='categories')
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='menu/categories/', blank=True, null=True)
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['sort_order', 'name']
        unique_together = ['restaurant', 'name']

    def __str__(self):
        return f'{self.restaurant.name} - {self.name}'


class MenuItem(models.Model):
    class DietTag(models.TextChoices):
        VEGETARIAN = 'vegetarian', 'Vegetarian'
        VEGAN = 'vegan', 'Vegan'
        SPICY = 'spicy', 'Achchiq'
        GLUTEN_FREE = 'gluten_free', 'Glutensiz'
        HALAL = 'halal', 'Halol'

    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='items')
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    image = models.ImageField(upload_to='menu/items/', blank=True, null=True)
    prep_time = models.PositiveIntegerField(default=15, help_text='Daqiqalarda')
    calories = models.PositiveIntegerField(null=True, blank=True)
    diet_tags = models.CharField(max_length=200, blank=True, help_text='Vergul bilan ajratilgan')
    is_available = models.BooleanField(default=True)
    is_popular = models.BooleanField(default=False)
    is_new = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['sort_order', 'name']

    def __str__(self):
        return self.name

    @property
    def restaurant(self):
        return self.category.restaurant

    def get_diet_tags_list(self):
        if not self.diet_tags:
            return []
        return [t.strip() for t in self.diet_tags.split(',') if t.strip()]


class Promotion(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='promotions')
    code = models.CharField(max_length=50)
    description = models.CharField(max_length=200, blank=True)
    discount_percent = models.PositiveIntegerField(default=10)
    min_order_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    max_uses = models.PositiveIntegerField(null=True, blank=True)
    used_count = models.PositiveIntegerField(default=0)
    valid_from = models.DateTimeField()
    valid_until = models.DateTimeField()
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ['restaurant', 'code']

    def __str__(self):
        return f'{self.code} ({self.discount_percent}%)'

    @property
    def is_valid(self):
        from django.utils import timezone
        now = timezone.now()
        if not self.is_active:
            return False
        if now < self.valid_from or now > self.valid_until:
            return False
        if self.max_uses and self.used_count >= self.max_uses:
            return False
        return True
