from django import forms

from restaurants.models import Restaurant, RestaurantStaff, Table


class RestaurantForm(forms.ModelForm):
    class Meta:
        model = Restaurant
        fields = [
            'name', 'description', 'logo', 'cover_image', 'address', 'city',
            'phone', 'email', 'theme_color', 'opening_time', 'closing_time',
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 4}),
            'address': forms.TextInput(attrs={'class': 'form-input'}),
            'city': forms.TextInput(attrs={'class': 'form-input'}),
            'phone': forms.TextInput(attrs={'class': 'form-input'}),
            'email': forms.EmailInput(attrs={'class': 'form-input'}),
            'theme_color': forms.TextInput(attrs={'class': 'form-input', 'type': 'color'}),
            'opening_time': forms.TimeInput(attrs={'class': 'form-input', 'type': 'time'}),
            'closing_time': forms.TimeInput(attrs={'class': 'form-input', 'type': 'time'}),
        }


class TableForm(forms.ModelForm):
    class Meta:
        model = Table
        fields = ['number', 'seats']
        widgets = {
            'number': forms.NumberInput(attrs={'class': 'form-input', 'min': 1}),
            'seats': forms.NumberInput(attrs={'class': 'form-input', 'min': 1}),
        }


class StaffForm(forms.ModelForm):
    username = forms.CharField(label='Oshpaz username')
    email = forms.EmailField(required=False)

    class Meta:
        model = RestaurantStaff
        fields = []

    def __init__(self, *args, **kwargs):
        self.restaurant = kwargs.pop('restaurant', None)
        super().__init__(*args, **kwargs)
