from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator

# Create your models here.

class Category(models.Model):
    title = models.CharField(max_length=255)
    slug = models.SlugField()

    def __str__(self):
        return self.title

class MenuItem(models.Model):
    title = models.CharField(max_length=255)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="category", default=1)
    price = models.DecimalField(max_digits=6, decimal_places=2, validators=[MinValueValidator(2)])
    inventory = models.IntegerField(null=True, blank=True, validators=[MinValueValidator(0)])
    is_discount_session = models.BooleanField(default=False)
    discount = models.SmallIntegerField(null=True , blank=True)

    def __str__(self):
        return f"{self.title} Price ₹{self.price}"

    @property
    def get_is_discount_session(self):
        return self.is_discount_session

    @property
    def get_discount(self):
        return self.discount


class Table(models.Model):
    table_no = models.SmallIntegerField(unique=True)
    is_reserved = models.BooleanField(default=False)

    def __str__(self):
        return f"Table no #{self.table_no} is Reserved" if self.is_reserved == True else f"Table no #{self.table_no} is Free"

    

class ReservationTable(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_book", blank=True, null=True)
    username = models.CharField(max_length=255)
    menuItems = models.JSONField()
    table_no = models.ForeignKey(Table, on_delete=models.CASCADE ,related_name="booked_table")
    booked_at = models.DateTimeField(auto_now_add=True)
    billing = models.BooleanField(default=False)
    total_bill = models.DecimalField(max_digits=6, decimal_places=2, null=True)


    def __str__(self):
        return f"Booking from {self.username} at table #{self.table_no} is unbilled " if self.billing  ==  False else f"Booking from {self.username} at table #{self.table_no} is Billing complete "


class FinalBill(models.Model):
    user = models.ForeignKey(ReservationTable, on_delete=models.CASCADE, related_name="user_billing")
    total_bill = models.DecimalField(max_digits=6, decimal_places=2)
    bill_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user"], name="unique_final_bill_per_reservation")
        ]

    def __str__(self):
        return f"{self.user.username} got bill of {self.total_bill}"