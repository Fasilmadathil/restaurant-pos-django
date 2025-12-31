from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User


class TableStatus(models.Model):
    code = models.CharField(max_length=20, unique=True)
    label = models.CharField(max_length=50)

    def __str__(self):
        return self.label

class Table(models.Model):
    number = models.IntegerField(unique=True)
    capacity = models.IntegerField(default=4)
    status = models.ForeignKey(TableStatus, on_delete=models.SET_NULL, null=True, blank=True, related_name='tables')

    def __str__(self):
        return f"Table {self.number} ({self.status.label if self.status else 'Unknown'})"

class Category(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

class MenuItem(models.Model):
    category = models.ForeignKey(Category, related_name='items', on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=6, decimal_places=2)
    description = models.TextField(blank=True, null=True)
    is_available = models.BooleanField(default=True)
    
    def __str__(self):
        return self.name

class Bill(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending Payment'),
        ('PAID', 'Paid'),
    ]
    table = models.ForeignKey(Table, related_name='bills', on_delete=models.CASCADE)
    total_amount = models.DecimalField(max_digits=8, decimal_places=2) # Subtotal
    tax_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    grand_total = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Bill {self.id} for Table {self.table.number}"

class Order(models.Model):
    STATUS_CHOICES = [
        ('PLACED', 'Placed'),
        ('IN_KITCHEN', 'In Kitchen'),
        ('SERVED', 'Served'),
    ]
    table = models.ForeignKey(Table, related_name='orders', on_delete=models.CASCADE)
    bill = models.ForeignKey(Bill, related_name='orders', on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PLACED')
    created_at = models.DateTimeField(auto_now_add=True)
    waiter = models.ForeignKey(User, related_name='orders', on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return f"Order {self.id} - Table {self.table.number}"

class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    item = models.ForeignKey(MenuItem, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=6, decimal_places=2, default=0.00) # Snapshot of price

    def save(self, *args, **kwargs):
        if self.price == 0:
            self.price = self.item.price
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.quantity}x {self.item.name}"

    @property
    def total_price(self):
        return self.price * self.quantity

class Notification(models.Model):
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    target_role = models.CharField(max_length=50, default='Kitchen')

    def __str__(self):
        return f"{self.target_role}: {self.message}"
