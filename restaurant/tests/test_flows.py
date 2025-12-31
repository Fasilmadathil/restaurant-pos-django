import pytest
from django.urls import reverse
from restaurant.models import Order, Bill, TableStatus, Notification

@pytest.mark.django_db
def test_dashboard_access_redirects_unauthenticated(client):
    url = reverse('dashboard')
    response = client.get(url)
    assert response.status_code == 302
    assert '/login/' in response.url

@pytest.mark.django_db
def test_waiter_can_create_order(client, waiter_user, table, menu_item):
    client.force_login(waiter_user)
    
    assert table.status.code == 'AVAILABLE'
    
    url = reverse('create_order', args=[table.id])
    data = {
        f'item_{menu_item.id}': 2
    }
    
    response = client.post(url, data)
    assert response.status_code == 302
    
    order = Order.objects.get(table=table)
    assert order.status == 'PLACED'
    assert order.items.count() == 1
    assert order.items.first().quantity == 2
    
    table.refresh_from_db()
    assert table.status.code == 'OCCUPIED'

@pytest.mark.django_db
def test_update_order_logic(client, waiter_user, table, menu_item):
    """Test the fix for updating existing orders"""
    client.force_login(waiter_user)
    
    url = reverse('create_order', args=[table.id])
    client.post(url, {f'item_{menu_item.id}': 1})
    
    client.post(url, {f'item_{menu_item.id}': 5})
    
    assert Order.objects.count() == 1
    order = Order.objects.first()
    assert order.items.first().quantity == 5
    table.refresh_from_db()
    assert table.status.code == 'OCCUPIED'

@pytest.mark.django_db
def test_cashier_can_generate_bill(client, cashier_user, table, menu_item, waiter_user):

    client.force_login(waiter_user)
    client.post(reverse('create_order', args=[table.id]), {f'item_{menu_item.id}': 2})
    client.logout()
    
    client.force_login(cashier_user)
    
    status_req = TableStatus.objects.get(code='BILL_REQUESTED')
    table.status = status_req
    table.save()
    
    gen_url = reverse('generate_bill', args=[table.id])
    response = client.post(gen_url)
    assert response.status_code == 302
    
    bill = Bill.objects.get(table=table)
    assert bill.status == 'PENDING'
    assert bill.total_amount == 10.00 
    assert bill.grand_total > 10.00 
    
    table.refresh_from_db()
    assert table.status.code == 'BILLED'

@pytest.mark.django_db
def test_pay_bill_completes_cycle(client, cashier_user, table, menu_item, waiter_user):
    client.force_login(waiter_user)
    client.post(reverse('create_order', args=[table.id]), {f'item_{menu_item.id}': 1})
    client.logout()
    
    client.force_login(cashier_user)
    client.post(reverse('generate_bill', args=[table.id]))
    bill = Bill.objects.first()
    
    pay_url = reverse('pay_bill', args=[bill.id])
    response = client.post(pay_url)
    assert response.status_code == 302
    
    
    bill.refresh_from_db()
    assert bill.status == 'PAID'
    assert bill.paid_at is not None
    
    table.refresh_from_db()
    assert table.status.code == 'AVAILABLE'

@pytest.mark.django_db
def test_kitchen_workflow_and_notifications(client, waiter_user, table, menu_item):
    client.force_login(waiter_user)
    
    client.post(reverse('create_order', args=[table.id]), {f'item_{menu_item.id}': 1})
    order = Order.objects.get(table=table)
    
    assert Notification.objects.filter(target_role='Kitchen').exists()
    
    kitchen_url = reverse('kitchen_view')
    client.post(kitchen_url, {'order_id': order.id, 'action': 'start_cooking'})
    
    order.refresh_from_db()
    assert order.status == 'IN_KITCHEN'
    
    client.post(kitchen_url, {'order_id': order.id, 'action': 'serve'})
    
    order.refresh_from_db()
    assert order.status == 'SERVED'

@pytest.mark.django_db
def test_permissions_enforcement(client, cashier_user, waiter_user, table):
    
    client.force_login(cashier_user)
    url = reverse('create_order', args=[table.id])
    response = client.post(url, {})
    assert response.status_code == 302 
    assert '/accounts/login/' in response.url
    
    client.logout()
    
    client.force_login(waiter_user)
    gen_url = reverse('generate_bill', args=[table.id])
    response = client.post(gen_url)
    assert response.status_code == 302
    assert '/accounts/login/' in response.url
