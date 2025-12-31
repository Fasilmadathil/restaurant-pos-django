import pytest
from django.contrib.auth.models import User, Group
from restaurant.models import Table, TableStatus, Category, MenuItem

@pytest.fixture
def setup_statuses():
    statuses = ['AVAILABLE', 'OCCUPIED', 'BILL_REQUESTED', 'BILLED', 'CLOSED']
    for s in statuses:
        TableStatus.objects.get_or_create(code=s, label=s.title().replace('_', ' '))

@pytest.fixture
def setup_roles():
    Group.objects.get_or_create(name='Waiter')
    Group.objects.get_or_create(name='Cashier')
    Group.objects.get_or_create(name='Manager')

@pytest.fixture
def waiter_user(db, setup_roles):
    user = User.objects.create_user(username='waiter', password='password')
    waiter_group = Group.objects.get(name='Waiter')
    user.groups.add(waiter_group)
    return user

@pytest.fixture
def cashier_user(db, setup_roles):
    user = User.objects.create_user(username='cashier', password='password')
    cashier_group = Group.objects.get(name='Cashier')
    user.groups.add(cashier_group)
    return user

@pytest.fixture
def manager_user(db, setup_roles):
    user = User.objects.create_user(username='manager', password='password')
    manager_group = Group.objects.get(name='Manager')
    user.groups.add(manager_group)
    return user

@pytest.fixture
def table(db, setup_statuses):
    status_avail = TableStatus.objects.get(code='AVAILABLE')
    return Table.objects.create(number=1, capacity=4, status=status_avail)

@pytest.fixture
def menu_item(db):
    cat = Category.objects.create(name='Starters')
    return MenuItem.objects.create(category=cat, name='Fries', price=5.00)
