from django import forms

from orders.models import Order, Reservation, Review
from restaurants.models import Table


class CheckoutForm(forms.Form):
    order_type = forms.ChoiceField(
        choices=Order.OrderType.choices,
        label='Buyurtma turi',
        widget=forms.RadioSelect(attrs={'class': 'order-type-radio'}),
    )
    table_number = forms.IntegerField(
        required=False,
        label='Stol raqami',
        min_value=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-input',
            'placeholder': 'Masalan: 5',
        }),
    )
    customer_name = forms.CharField(
        max_length=100, required=False, label='Ism',
        widget=forms.TextInput(attrs={'class': 'form-input'}),
    )
    customer_phone = forms.CharField(
        max_length=20, required=False, label='Telefon',
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': '+998901234567'}),
    )
    delivery_address = forms.CharField(
        required=False, label='Yetkazish manzili',
        widget=forms.Textarea(attrs={'class': 'form-input', 'rows': 2}),
    )
    notes = forms.CharField(
        required=False, label='Qo\'shimcha izoh',
        widget=forms.Textarea(attrs={'class': 'form-input', 'rows': 2}),
    )
    promo_code = forms.CharField(
        required=False, label='Promo kod',
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Masalan: OSH10'}),
    )

    def __init__(self, *args, restaurant=None, table_from_qr=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.restaurant = restaurant
        self.table_from_qr = table_from_qr
        if table_from_qr:
            self.fields['table_number'].initial = table_from_qr.number
            self.fields['table_number'].widget.attrs['readonly'] = True

    def clean(self):
        cleaned = super().clean()
        order_type = cleaned.get('order_type')
        table_number = cleaned.get('table_number')

        if order_type == Order.OrderType.DINE_IN:
            if not table_number and not self.table_from_qr:
                self.add_error(
                    'table_number',
                    'Restoranda ovqatlanayotgan bo\'lsangiz, stol raqamini kiriting.',
                )
            elif table_number and self.restaurant:
                if not Table.objects.filter(
                    restaurant=self.restaurant,
                    number=table_number,
                    is_active=True,
                ).exists():
                    self.add_error('table_number', f'Stol #{table_number} bu restoranda topilmadi.')

        if order_type == Order.OrderType.DELIVERY and not cleaned.get('delivery_address'):
            self.add_error('delivery_address', 'Yetkazish uchun manzilni kiriting.')

        return cleaned


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'comment']
        widgets = {
            'rating': forms.NumberInput(attrs={'class': 'form-input', 'min': 1, 'max': 5}),
            'comment': forms.Textarea(attrs={'class': 'form-input', 'rows': 4, 'placeholder': 'Tajribangizni yozing...'}),
        }


class ReservationForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = ['date', 'time', 'guests', 'special_requests']
        widgets = {
            'date': forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}),
            'time': forms.TimeInput(attrs={'class': 'form-input', 'type': 'time'}),
            'guests': forms.NumberInput(attrs={'class': 'form-input', 'min': 1}),
            'special_requests': forms.Textarea(attrs={'class': 'form-input', 'rows': 3}),
        }
