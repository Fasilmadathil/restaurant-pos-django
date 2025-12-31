from django.db import models
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone

class Table(models.Model):
    STATUS_CHOICES = [
        ('AVAILABLE', 'Available'),
        ('OCCUPIED', 'Occupied'),
        ('BILL_REQUESTED', 'Bill Requested'),
        ('CLOSED', 'Closed'),
    ]

    number = models.IntegerField(unique=True)
    capacity = models.IntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='AVAILABLE')

    def __str__(self):
        return f"Table {self.number} ({self.status})"

class Category(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "Categories"

class MenuItem(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=6, decimal_places=2)
    is_available = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} - ${self.price}"

class Order(models.Model):
    STATUS_CHOICES = [
        ('PLACED', 'Placed'),
        ('IN_KITCHEN', 'In Kitchen'),
        ('SERVED', 'Served'),
        ('COMPLETED', 'Completed'), # Added Completed for logic flow
    ]

    table = models.ForeignKey(Table, on_delete=models.CASCADE, related_name='orders')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PLACED')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Order {self.id} for Table {self.table.number}"

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.quantity}x {self.menu_item.name}"

    @property
    def total_price(self):
        return self.quantity * self.menu_item.price

class Bill(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending Payment'),
        ('PAID', 'Paid'),
    ]

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='bill')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Bill for Order {self.order.id} - {self.status}"

class Notification(models.Model):
    message = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    # Target group could be added, implicit 'Kitchen' for now

    def __str__(self):
        return self.message

# --- Signals/Logic ---

@receiver(post_save, sender=Order)
def order_status_change(sender, instance, created, **kwargs):
    if created:
        # Auto-set table to OCCUPIED
        instance.table.status = 'OCCUPIED'
        instance.table.save()
        
        # Create Kitchen Notification
        Notification.objects.create(message=f"New Order #{instance.id} for Table {instance.table.number}")

@receiver(post_save, sender=Bill)
def bill_paid_updates(sender, instance, created, **kwargs):
    if instance.status == 'PAID':
        # Table becomes AVAILABLE
        table = instance.order.table
        table.status = 'AVAILABLE'
        table.save()
        
        # Close order technically? Or just leave it as handled.
        instance.order.status = 'COMPLETED'
        instance.order.save()
