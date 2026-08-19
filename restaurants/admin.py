from django.contrib import admin

from .models import Restaurant, RestaurantStaff, Table


class TableInline(admin.TabularInline):
    model = Table
    extra = 1


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ['name', 'city', 'owner', 'is_active', 'is_featured', 'average_rating']
    list_filter = ['is_active', 'is_featured', 'city']
    prepopulated_fields = {'slug': ('name',)}
    inlines = [TableInline]


@admin.register(RestaurantStaff)
class RestaurantStaffAdmin(admin.ModelAdmin):
    list_display = ['user', 'restaurant', 'is_active']


@admin.register(Table)
class TableAdmin(admin.ModelAdmin):
    list_display = ['restaurant', 'number', 'seats', 'is_active']
