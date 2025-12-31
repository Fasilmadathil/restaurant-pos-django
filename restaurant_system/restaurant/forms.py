from django import forms
from .models import Order, OrderItem, MenuItem

class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['table']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only show available tables in dropdown? 
        # Or maybe the view handles assigning to the specific table.
        # This form might be for the "New Order" page if not pre-selected.
        pass

class OrderItemForm(forms.ModelForm):
    menu_item = forms.ModelChoiceField(queryset=MenuItem.objects.filter(is_available=True))
    
    class Meta:
        model = OrderItem
        fields = ['menu_item', 'quantity']
