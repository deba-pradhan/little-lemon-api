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
    stock = serializers.IntegerField(source="inventory", required=False, min_value=0)

    def validate_title(self, value):
        return bleach.clean(value)
    
    class Meta:
        model = MenuItem
        fields = ['id', 'title', 'category', 'price', 'inventory', 'stock', 'price_after_task']

        extra_kwargs = {
            "price":{
                "min_value":2
            }
        }

    def after_task(self, product:MenuItem):
        return round(product.price * Decimal(1.1), 2)


class TableSerializer(serializers.ModelSerializer):
    def validate_table_no(self, value):
        return bleach.clean(str(value))

    def to_internal_value(self, data):
        if "is_reserved" in data and not isinstance(data["is_reserved"], bool):
            raise serializers.ValidationError({
                "is_reserved": "is_reserved must be a boolean."
            })
        return super().to_internal_value(data)

    class Meta:
        model = Table
        fields = ['id', 'table_no','is_reserved']


class ReservationSerializer(serializers.ModelSerializer):
    table_no = TableSerializer(read_only=True)

    
    def validate_username(self, value):
        return clean_value(value)

    def validate_menuItems(self, value):
        if not isinstance(value, (dict, list)):
            raise serializers.ValidationError("menuItems must be a JSON object or array.")
        return value

    def validate_billing(self, value):
        if not isinstance(value, bool):
            raise serializers.ValidationError("billing must be a boolean.")
        return value

    def validate_total_bill(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("total_bill cannot be negative.")
        return value

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["username"] = bleach.clean(str(data["username"]))
        return data

    class Meta:
        model = ReservationTable
        fields = ['id', 'username', 'menuItems', 'table_no', 'booked_at', 'billing', 'total_bill']