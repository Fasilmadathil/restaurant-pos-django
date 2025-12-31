from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group
from restaurant.models import Table, Category, MenuItem, TableStatus

class Command(BaseCommand):
    help = 'Seeds initial data for the Restaurant System'

    def handle(self, *args, **kwargs):
        self.stdout.write("Creating Groups...")
        waiter_group, _ = Group.objects.get_or_create(name='Waiter')
        cashier_group, _ = Group.objects.get_or_create(name='Cashier')
        manager_group, _ = Group.objects.get_or_create(name='Manager')
        
        self.stdout.write("Granting Admin Access to Managers...")
        manager_group.user_set.all().update(is_staff=True)

        self.stdout.write("Creating Users...")
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@example.com', 'admin')
            self.stdout.write(self.style.SUCCESS("Created Superuser: admin/admin"))

        def create_staff(username, pwd, group):
            if not User.objects.filter(username=username).exists():
                u = User.objects.create_user(username, '', pwd)
                u.groups.add(group)
                if group.name == 'Manager':
                    u.is_staff = True
                    u.save()
                self.stdout.write(self.style.SUCCESS(f"Created {username}/{pwd}"))
            else:
                u = User.objects.get(username=username)
                u.groups.add(group)
                if group.name == 'Manager' and not u.is_staff:
                    u.is_staff = True
                    u.save()

        create_staff('waiter', 'waiter123', waiter_group)
        create_staff('cashier', 'cashier123', cashier_group)
        create_staff('manager', 'manager123', manager_group)

        self.stdout.write("Creating Table Statuses...")
        status_available = None
        statuses = ['AVAILABLE', 'OCCUPIED', 'BILL_REQUESTED', 'BILLED', 'CLOSED']
        for code in statuses:
            obj, _ = TableStatus.objects.get_or_create(
                code=code, 
                defaults={'label': code.title().replace('_', ' ')}
            )
            if code == 'AVAILABLE':
                status_available = obj

        self.stdout.write("Creating Tables...")
        for i in range(1, 7):
            Table.objects.get_or_create(number=i, defaults={'capacity': 4, 'status': status_available})
        
        self.stdout.write("Creating Menu...")
        cat_starter, _ = Category.objects.get_or_create(name='Starters')
        cat_main, _ = Category.objects.get_or_create(name='Main Course')
        cat_drink, _ = Category.objects.get_or_create(name='Drinks')
        cat_dessert, _ = Category.objects.get_or_create(name='Desserts')

        items = [
            (cat_starter, 'Garlic Bread', 5.00),
            (cat_starter, 'Chicken Wings', 8.50),
            (cat_main, 'Burger', 12.00),
            (cat_main, 'Pizza', 14.00),
            (cat_main, 'Pasta', 13.00),
            (cat_drink, 'Coke', 2.50),
            (cat_drink, 'Water', 1.00),
            (cat_dessert, 'cake', 1.50),
            (cat_dessert, 'ice cream', 2.00)
        ]

        for cat, name, price in items:
            MenuItem.objects.update_or_create(
                category=cat, 
                name=name, 
                defaults={'price': price}
            )

        self.stdout.write(self.style.SUCCESS("Setup Complete!"))
