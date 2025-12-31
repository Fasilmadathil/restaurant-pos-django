from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from .models import Table, MenuItem, Order, OrderItem, Bill, Category, Notification, TableStatus
from django.core.exceptions import PermissionDenied
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.db import transaction
from decimal import Decimal
from django.db import models
from django.conf import settings
from django.contrib import messages
from .forms import MenuItemForm, CategoryForm


def is_waiter(user):
    return user.groups.filter(name='Waiter').exists() or user.is_superuser


def is_cashier(user):
    return user.groups.filter(name='Cashier').exists() or user.is_superuser


def is_manager(user):
    return user.groups.filter(name='Manager').exists() or user.is_superuser


def is_admin_or_manager(user):
    return user.is_superuser or user.groups.filter(name='Manager').exists()




@login_required
def dashboard(request):
    tables = Table.objects.all().prefetch_related('orders').order_by('number')

    for table in tables:
        if table.status.code == 'AVAILABLE':
            table.active_order_status = None
        else:
            latest_order = table.orders.filter(bill__isnull=True).last()
            table.active_order_status = latest_order.get_status_display() if latest_order else None
        latest_bill = Bill.objects.filter(table=table).order_by('-created_at').first()
        table.latest_bill = latest_bill

    return render(request, 'dashboard.html', {'tables': tables})

@login_required
@user_passes_test(lambda u: is_waiter(u) or is_manager(u))
def create_order(request, table_id):
    table = get_object_or_404(Table, id=table_id)
    existing_order = table.orders.filter(status__in=['PLACED', 'IN_KITCHEN'], bill__isnull=True).first()

    if request.method == 'POST':
        items_data = []
        for key, value in request.POST.items():
            if key.startswith('item_'):
                try:
                    item_id = int(key.split('_')[1])
                    qty = int(value)
                except ValueError:
                    qty = 0
                
                if qty < 0: qty = 0
                if qty > 100: qty = 100
                
                items_data.append((item_id, qty))

        if existing_order:
            order = existing_order
            current_order_items = {item.item_id: item for item in order.items.all()}
            
            has_changes = False

            for item_id, qty in items_data:
                item_in_db = current_order_items.get(item_id)
                
                if qty > 0:
                    if item_in_db:
                        if item_in_db.quantity != qty:
                            item_in_db.quantity = qty
                            item_in_db.save()
                            has_changes = True
                    else:
                        menu_item = MenuItem.objects.get(id=item_id)
                        OrderItem.objects.create(order=order, item=menu_item, quantity=qty)
                        has_changes = True
                else:
                    if item_in_db:
                        item_in_db.delete()
                        has_changes = True

            if has_changes:
                Notification.objects.create(
                    target_role='Kitchen',
                    message=f"Order Updated for Table {table.number} (Order #{order.id})"
                )

            if table.status.code != 'OCCUPIED':
                table.status = TableStatus.objects.get(code='OCCUPIED')
                table.save()

        else:
            valid_items = [(img_id, q) for img_id, q in items_data if q > 0]
            if valid_items:
                order = Order.objects.create(
                    table=table, waiter=request.user, status='PLACED')

                for item_id, qty in valid_items:
                    menu_item = MenuItem.objects.get(id=item_id)
                    OrderItem.objects.create(
                        order=order, item=menu_item, quantity=qty)

                status_occupied = TableStatus.objects.get(code='OCCUPIED')
                table.status = status_occupied
                table.save()
                
                Notification.objects.create(
                    target_role='Kitchen',
                    message=f"New Order for Table {table.number} (Order #{order.id})"
                )

        return redirect('dashboard')

    categories = Category.objects.all().prefetch_related(
        models.Prefetch(
            'items', queryset=MenuItem.objects.filter(is_available=True))
    )
    
    initial_quantities = {}
    if existing_order:
        for item in existing_order.items.all():
            initial_quantities[item.item_id] = item.quantity

    for category in categories:
        for item in category.items.all():
            item.current_quantity = initial_quantities.get(item.id, 0)
            
    return render(request, 'create_order.html', {
        'table': table, 
        'categories': categories,
        'existing_order': existing_order
    })


@login_required
def kitchen_view(request):
    orders = Order.objects.filter(
        status__in=['PLACED', 'IN_KITCHEN']).order_by('created_at')
    notifications = Notification.objects.filter(
        target_role='Kitchen', is_read=False).order_by('-created_at')

    if request.method == 'POST':
        if 'dismiss_notification' in request.POST:
            notif_id = request.POST.get('dismiss_notification')
            n = get_object_or_404(Notification, id=notif_id)
            n.is_read = True
            n.save()
            return redirect('kitchen_view')

        if not (is_waiter(request.user) or is_manager(request.user)):
            raise PermissionDenied

        order_id = request.POST.get('order_id')
        action = request.POST.get('action')
        order = get_object_or_404(Order, id=order_id)

        if action == 'start_cooking' and order.status == 'PLACED':
            order.status = 'IN_KITCHEN'
            order.save()
        elif action == 'serve' and order.status == 'IN_KITCHEN':
            order.status = 'SERVED'
            order.save()

        return redirect('kitchen_view')
    return render(request, 'kitchen.html', {'orders': orders, 'notifications': notifications})


@login_required
@user_passes_test(lambda u: is_waiter(u) or is_manager(u))
def request_bill(request, table_id):
    table = get_object_or_404(Table, id=table_id)
    if table.status and table.status.code == 'OCCUPIED':
        table.status = TableStatus.objects.get(code='BILL_REQUESTED')
        table.save()
    return redirect('dashboard')


@login_required
@user_passes_test(lambda u: is_cashier(u) or is_manager(u))
@require_POST
@transaction.atomic
def generate_bill(request, table_id):
    table = get_object_or_404(Table, id=table_id)

    orders = table.orders.filter(bill__isnull=True)

    if not orders.exists():
        pending_bill = Bill.objects.filter(table=table, status='PENDING').last()
        if pending_bill:
            return redirect('pay_bill', bill_id=pending_bill.id)
        return redirect('dashboard')

    total = Decimal('0.00')
    for order in orders:
        for order_item in order.items.all():
            total += order_item.total_price

    tax = total * Decimal(str(settings.TAX_RATE))
    grand_total = total + tax

    bill = Bill.objects.create(
        table=table,
        total_amount=total,
        tax_amount=tax,
        grand_total=grand_total,
        status='PENDING'
    )

    orders.update(bill=bill)

    table.status = TableStatus.objects.get(code='BILLED')
    table.save()

    return redirect('pay_bill', bill_id=bill.id)


@login_required
@user_passes_test(lambda u: is_cashier(u) or is_manager(u))
def pay_bill(request, bill_id):
    bill = get_object_or_404(Bill, id=bill_id)
    if request.method == 'POST':
        bill.status = 'PAID'
        bill.paid_at = timezone.now()
        bill.save()

        bill.table.status = TableStatus.objects.get(code='AVAILABLE')
        bill.table.save()

        return redirect('dashboard')

    return render(request, 'bill_detail.html', {
        'bill': bill,
        'tax_percentage': int(settings.TAX_RATE * 100)
    })


@login_required
@user_passes_test(is_manager)
def daily_report(request):
    today = timezone.now().date()
    bills = Bill.objects.filter(status='PAID', paid_at__date=today)

    total_revenue = sum(bill.grand_total for bill in bills)
    total_bills = bills.count()
    from django.db.models import Sum

    top_items = OrderItem.objects.filter(
        order__bill__status='PAID',
        order__bill__paid_at__date=today
    ).values('item__name').annotate(total_qty=Sum('quantity')).order_by('-total_qty')[:5]

    return render(request, 'daily_report.html', {
        'total_revenue': total_revenue,
        'total_bills': total_bills,
        'top_items': top_items,
        'today': today
    })


@login_required
@user_passes_test(is_admin_or_manager)
def menu_management(request):
    categories = Category.objects.all().prefetch_related('items')
    return render(request, 'menu_management.html', {
        'categories': categories
    })


@login_required
@user_passes_test(is_admin_or_manager)
def add_menu_item(request):
    if request.method == 'POST':
        form = MenuItemForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, f'Menu item "{form.cleaned_data["name"]}" added successfully!')
            return redirect('menu_management')
    else:
        form = MenuItemForm()
    
    return render(request, 'menu_item_form.html', {
        'form': form,
        'title': 'Add Menu Item'
    })


@login_required
@user_passes_test(is_admin_or_manager)
def edit_menu_item(request, item_id):
    item = get_object_or_404(MenuItem, id=item_id)
    
    if request.method == 'POST':
        form = MenuItemForm(request.POST, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, f'Menu item "{form.cleaned_data["name"]}" updated successfully!')
            return redirect('menu_management')
    else:
        form = MenuItemForm(instance=item)
    
    return render(request, 'menu_item_form.html', {
        'form': form,
        'title': 'Edit Menu Item',
        'item': item
    })


@login_required
@user_passes_test(is_admin_or_manager)
@require_POST
def delete_menu_item(request, item_id):
    item = get_object_or_404(MenuItem, id=item_id)
    item_name = item.name
    item.delete()
    messages.success(request, f'Menu item "{item_name}" deleted successfully!')
    return redirect('menu_management')


@login_required
@user_passes_test(is_admin_or_manager)
def add_category(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, f'Category "{form.cleaned_data["name"]}" added successfully!')
            return redirect('menu_management')
    else:
        form = CategoryForm()
    
    return render(request, 'category_form.html', {
        'form': form,
        'title': 'Add Category'
    })


@login_required
@user_passes_test(is_admin_or_manager)
@require_POST
def delete_category(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    
    if category.items.exists():
        messages.error(request, f'Cannot delete category "{category.name}" because it has menu items. Please delete or move the items first.')
    else:
        category_name = category.name
        category.delete()
        messages.success(request, f'Category "{category_name}" deleted successfully!')
    
    return redirect('menu_management')
