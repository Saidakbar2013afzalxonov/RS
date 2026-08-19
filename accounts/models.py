from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Restoran direktori'
        CHEF = 'chef', 'Oshpaz'
        CUSTOMER = 'customer', 'Mijoz'

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    phone = models.CharField(max_length=20, blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.get_full_name() or self.username} ({self.get_role_display()})'

    @property
    def is_restaurant_admin(self):
        return self.role == self.Role.ADMIN

    @property
    def is_chef(self):
        return self.role == self.Role.CHEF

    @property
    def is_customer(self):
        return self.role == self.Role.CUSTOMER
