from django import forms

from menu.models import Category, MenuItem, Promotion


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description', 'image', 'sort_order', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 3}),
            'sort_order': forms.NumberInput(attrs={'class': 'form-input'}),
        }


class MenuItemForm(forms.ModelForm):
    class Meta:
        model = MenuItem
        fields = [
            'category', 'name', 'description', 'price', 'image',
            'prep_time', 'calories', 'diet_tags', 'is_available',
            'is_popular', 'is_new', 'sort_order',
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 3}),
            'price': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01'}),
            'prep_time': forms.NumberInput(attrs={'class': 'form-input'}),
            'calories': forms.NumberInput(attrs={'class': 'form-input'}),
            'diet_tags': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'vegetarian, spicy, halal'}),
            'sort_order': forms.NumberInput(attrs={'class': 'form-input'}),
            'category': forms.Select(attrs={'class': 'form-input'}),
        }


class PromotionForm(forms.ModelForm):
    class Meta:
        model = Promotion
        fields = [
            'code', 'description', 'discount_percent', 'min_order_amount',
            'max_uses', 'valid_from', 'valid_until', 'is_active',
        ]
        widgets = {
            'code': forms.TextInput(attrs={'class': 'form-input'}),
            'description': forms.TextInput(attrs={'class': 'form-input'}),
            'discount_percent': forms.NumberInput(attrs={'class': 'form-input'}),
            'min_order_amount': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01'}),
            'max_uses': forms.NumberInput(attrs={'class': 'form-input'}),
            'valid_from': forms.DateTimeInput(attrs={'class': 'form-input', 'type': 'datetime-local'}),
            'valid_until': forms.DateTimeInput(attrs={'class': 'form-input', 'type': 'datetime-local'}),
        }
