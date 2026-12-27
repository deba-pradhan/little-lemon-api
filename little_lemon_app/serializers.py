from .models import Category, MenuItem
from rest_framework import serializers
from decimal import Decimal
from .models import Table, ReservationTable
import bleach


def clean_value(value, *kwags):
    return bleach.clean(value)


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'slug', 'title']


class MenuItemSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    price_after_task = serializers.SerializerMethodField(method_name="after_task")

    def validate_title(self, value):
        return bleach.clean(value)
    
    class Meta:
        model = MenuItem
        fields = ['id', 'title', 'category', 'price', 'stock', 'price_after_task']

        extra_kwargs = {
            "price":{
                "min_value":2
            },
            "stock":{
                "source":"inventory",
                "min_value":0
            },
            "price_after_task":{
                "decimal_places":2
            }
        }

    def after_task(self, product:MenuItem):
        return round(product.price * Decimal(1.1), 2)


class TableSerializer(serializers.ModelSerializer):
    def validate_table_no(self, value):
        return bleach.claen(value)
    def validate_is_reserved(self, value):
        return bleach.clean(value)

    class Meta:
        model = Table
        fields = ['id', 'table_no','is_reserved']


class ReservationSerializer(serializers.ModelSerializer):
    table_no = TableSerializer(read_only=True)

    
    def validate_username(self, value):
        return clean_value(value)

    def validate_menuItems(self, value):
        return clean_value(value)

    def validate_billing(self, value):
        return clean_value(value)

    def validate_total_bill(self, value):
        return clean_value(value)

    class Meta:
        model = ReservationTable
        fields = ['id', 'username', 'menuItems', 'table_no', 'booked_at', 'billing', 'total_bill']