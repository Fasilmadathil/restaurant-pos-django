from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum
from .models import Table, Order, OrderItem, MenuItem, Category, Bill, Notification
from .forms import OrderItemForm

@login_required
def dashboard(request):
    tables = Table.objects.all().order_by('number')
    return render(request, 'restaurant/dashboard.html', {'tables': tables})

@login_required
def create_order(request, table_id):
    table = get_object_or_404(Table, id=table_id)
    if table.status != 'AVAILABLE':
        messages.error(request, "Table is not available for new orders.")
        return redirect('dashboard')
    
    # Create Order
    order = Order.objects.create(table=table, status='PLACED')
    # Table status handled by signal
    
    return redirect('order_detail', order_id=order.id)

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    order_items = order.items.all()
    categories = Category.objects.all().prefetch_related('menuitem_set')
    
    current_total = sum(item.total_price for item in order_items)

    if request.method == 'POST':
        # Simple Add Item handling directly in view or separate?
        # Let's keep separate view for adding items to keep this clean
        pass

    return render(request, 'restaurant/order_detail.html', {
        'order': order,
        'order_items': order_items,
        'categories': categories,
        'current_total': current_total
    })

@login_required
def add_item(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    if request.method == 'POST':
        item_id = request.POST.get('menu_item')
        quantity = int(request.POST.get('quantity', 1))
        
        menu_item = get_object_or_404(MenuItem, id=item_id)
        
        # Check if item exists in order
        existing_item = OrderItem.objects.filter(order=order, menu_item=menu_item).first()
        if existing_item:
            existing_item.quantity += quantity
            existing_item.save()
        else:
            OrderItem.objects.create(order=order, menu_item=menu_item, quantity=quantity)
            
        messages.success(request, f"Added {menu_item.name}")
    return redirect('order_detail', order_id=order.id)

@login_required
def generate_bill(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    if hasattr(order, 'bill'):
        return redirect('bill_detail', bill_id=order.bill.id)
    
    # Logic: Validate
    total = sum(item.total_price for item in order.items.all())
    tax = total * 0.05 # 5% flat tax
    
    bill = Bill.objects.create(order=order, total_amount=total + int(tax), tax_amount=tax) # Casting tax to int/decimal issue? Decimal * float returns float. Need Decimal.
    # Quick fix: Decimal
    from decimal import Decimal
    tax = total * Decimal('0.05')
    bill.total_amount = total + tax
    bill.tax_amount = tax
    bill.save()
    
    # Update Table Status
    order.table.status = 'BILL_REQUESTED'
    order.table.save()
    
    return redirect('bill_detail', bill_id=bill.id)

@login_required
def bill_detail(request, bill_id):
    bill = get_object_or_404(Bill, id=bill_id)
    return render(request, 'restaurant/bill_detail.html', {'bill': bill})

@login_required
def pay_bill(request, bill_id):
    bill = get_object_or_404(Bill, id=bill_id)
    bill.status = 'PAID'
    bill.save()
    # Signal handles table status
    messages.success(request, f"Bill {bill.id} Paid! Table is now free.")
    return redirect('dashboard')

@login_required
def kitchen_dashboard(request):
    # Orders that are Placed or In Kitchen
    active_orders = Order.objects.filter(status__in=['PLACED', 'IN_KITCHEN']).order_by('created_at')
    return render(request, 'restaurant/kitchen.html', {'orders': active_orders})

@login_required
def update_order_status(request, order_id, status):
    order = get_object_or_404(Order, id=order_id)
    if status in ['IN_KITCHEN', 'SERVED']:
        order.status = status
        order.save()
    return redirect('kitchen_dashboard')
