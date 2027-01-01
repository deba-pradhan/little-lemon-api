from decimal import Decimal

from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category, FinalBill, MenuItem, ReservationTable, Table
from .serializers import (
    CategorySerializer,
    MenuItemSerializer,
    ReservationSerializer,
    TableSerializer,
)


class SerializerTests(APITestCase):
    def setUp(self):
        self.category = Category.objects.create(title="Main", slug="main")
        self.item = MenuItem.objects.create(
            title="Soup",
            category=self.category,
            price=Decimal("10.00"),
            inventory=5,
        )

    def test_category_serializer(self):
        data = CategorySerializer(self.category).data
        self.assertEqual(data["title"], "Main")
        self.assertEqual(data["slug"], "main")

    def test_menu_item_serializer_rejects_negative_price_and_stock(self):
        for payload in (
            {"title": "Bad price", "price": "-1.00", "stock": 1},
            {"title": "Bad stock", "price": "10.00", "stock": -1},
        ):
            with self.subTest(payload=payload):
                serializer = MenuItemSerializer(data=payload)
                self.assertFalse(serializer.is_valid())

    def test_menu_item_rejects_non_numeric_price(self):
        serializer = MenuItemSerializer(
            data={"title": "Bad", "price": "not-a-price", "stock": 1}
        )
        self.assertFalse(serializer.is_valid())

    def test_menu_item_calculates_marked_up_price(self):
        data = MenuItemSerializer(self.item).data
        self.assertEqual(Decimal(str(data["price_after_task"])), Decimal("11.00"))

    def test_reservation_serializer_sanitizes_username(self):
        table = Table.objects.create(table_no=1)
        reservation = ReservationTable.objects.create(
            username="<script>alert(1)</script>",
            menuItems={"orders": []},
            table_no=table,
            total_bill=Decimal("0.00"),
        )
        data = ReservationSerializer(reservation).data
        self.assertNotIn("<script>", data["username"])

    def test_table_serializer_rejects_reserved_non_boolean(self):
        serializer = TableSerializer(
            data={"table_no": 1, "is_reserved": "yes"},
        )
        self.assertFalse(serializer.is_valid())


class AuthenticationAndLoginTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="brutal-user",
            password="strong-password",
        )

    def test_valid_login(self):
        response = self.client.post(
            "/api/login/",
            {"username": "brutal-user", "password": "strong-password"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_invalid_password_does_not_login(self):
        response = self.client.post(
            "/api/login/",
            {"username": "brutal-user", "password": "wrong"},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_credentials_fail(self):
        response = self.client.post("/api/login/", {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_sql_injection_style_credentials_do_not_authenticate(self):
        response = self.client.post(
            "/api/login/",
            {"username": "' OR 1=1 --", "password": "anything"},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class CatalogSecurityTests(APITestCase):
    def setUp(self):
        self.category = Category.objects.create(title="Lunch", slug="lunch")
        self.item = MenuItem.objects.create(
            title="Pasta",
            category=self.category,
            price=Decimal("12.00"),
            inventory=10,
        )
        self.user = User.objects.create_user(
            username="customer",
            password="password",
        )
        self.staff = User.objects.create_user(
            username="staff",
            password="password",
            is_staff=True,
        )

    def test_public_catalog_reads(self):
        self.assertEqual(
            self.client.get("/api/category/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.get("/api/menu-items/").status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.get(f"/api/menu-items/{self.item.id}").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_anonymous_cannot_create_category_or_menu_items(self):
        category_response = self.client.post(
            "/api/category/",
            [{"title": "Injected", "slug": "injected"}],
            format="json",
        )
        menu_response = self.client.post(
            "/api/menu-items/",
            [{
                "title": "Injected",
                "price": "9999.00",
                "stock": 99,
            }],
            format="json",
        )
        self.assertEqual(category_response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(menu_response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Category.objects.filter(slug="injected").exists())
        self.assertFalse(MenuItem.objects.filter(title="Injected").exists())

    def test_authenticated_non_staff_cannot_mutate_catalog(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(
            "/api/menu-items/",
            [{"title": "Injected", "price": "9999.00", "stock": 99}],
            format="json",
        )
        delete_response = self.client.delete(f"/api/menu-items/{self.item.id}")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(delete_response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(MenuItem.objects.filter(id=self.item.id).exists())

    def test_staff_can_create_and_delete_items(self):
        self.client.force_authenticate(self.staff)
        create_response = self.client.post(
            "/api/menu-items/",
            [{
                "title": "Staff item",
                "price": "20.00",
                "stock": 7,
            }],
            format="json",
            
        )
        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        created = MenuItem.objects.get(title="Staff item")
        delete_response = self.client.delete(f"/api/menu-items/{created.id}")
        self.assertIn(delete_response.status_code, (200, 204))
        self.assertFalse(MenuItem.objects.filter(id=created.id).exists())

    def test_negative_price_and_negative_stock_are_rejected_for_staff(self):
        self.client.force_authenticate(self.staff)
        response = self.client.post(
            "/api/menu-items/",
            [
                {"title": "Negative price", "price": "-5.00", "stock": 2},
                {"title": "Negative stock", "price": "5.00", "stock": -2},
            ],
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(MenuItem.objects.filter(title__startswith="Negative").exists())


class ReservationAndBillingTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="reserving-user",
            password="password",
        )
        self.staff = User.objects.create_user(
            username="billing-staff",
            password="password",
            is_staff=True,
        )
        self.category = Category.objects.create(title="Dinner", slug="dinner")
        self.item = MenuItem.objects.create(
            title="Risotto",
            category=self.category,
            price=Decimal("20.00"),
            inventory=50,
        )
        self.table = Table.objects.create(table_no=7)

    def reserve(self, orders):
        return self.client.post(
            "/api/reservation-api-post/",
            {
                "menuList": {"orders": orders},
                "table-no": str(self.table.table_no),
            },
            format="json",
        )

    def test_anonymous_reservation_is_rejected(self):
        response = self.reserve([{"item_id": self.item.id, "quantity": 1}])
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(ReservationTable.objects.exists())

    def test_authenticated_reservation_uses_authenticated_username(self):
        self.client.force_authenticate(self.user)
        response = self.reserve([
            {
                "item_id": self.item.id,
                "quantity": 2,
                "price": "0.01",
            }
        ])
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        reservation = ReservationTable.objects.get()
        self.assertEqual(reservation.user, self.user)
        self.assertEqual(reservation.username, self.user.username)
        self.assertEqual(reservation.total_bill, Decimal("44.00"))
        self.table.refresh_from_db()
        self.assertTrue(self.table.is_reserved)

    def test_negative_quantity_is_rejected(self):
        self.client.force_authenticate(self.user)
        response = self.reserve([{"item_id": self.item.id, "quantity": -1}])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(ReservationTable.objects.exists())

    def test_zero_quantity_is_rejected(self):
        self.client.force_authenticate(self.user)
        response = self.reserve([{"item_id": self.item.id, "quantity": 0}])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_quantity_over_ten_is_rejected(self):
        self.client.force_authenticate(self.user)
        response = self.reserve([{"item_id": self.item.id, "quantity": 11}])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_string_quantity_is_rejected(self):
        self.client.force_authenticate(self.user)
        response = self.reserve([{"item_id": self.item.id, "quantity": "2"}])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unknown_menu_item_is_rejected(self):
        self.client.force_authenticate(self.user)
        response = self.reserve([{"item_id": 999999, "quantity": 1}])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_reserved_table_is_rejected(self):
        self.table.is_reserved = True
        self.table.save()
        self.client.force_authenticate(self.user)
        response = self.reserve([{"item_id": self.item.id, "quantity": 1}])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(ReservationTable.objects.exists())

    def test_unknown_table_is_rejected(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(
            "/api/reservation-api-post/",
            {
                "menuList": {"orders": [{"item_id": self.item.id, "quantity": 1}]},
                "table-no": "999",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_client_cannot_set_price_or_total_bill(self):
        self.client.force_authenticate(self.user)
        response = self.reserve([
            {
                "item_id": self.item.id,
                "quantity": 1,
                "price": "-999",
                "total_bill": "-999",
            }
        ])
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        reservation = ReservationTable.objects.get()
        self.assertEqual(reservation.total_bill, Decimal("22.00"))

    def test_staff_can_bill_once_but_not_twice(self):
        reservation = ReservationTable.objects.create(
            user=self.user,
            username=self.user.username,
            menuItems={"orders": [{"item_id": self.item.id, "quantity": 1}]},
            table_no=self.table,
            total_bill=Decimal("22.00"),
        )
        self.table.is_reserved = True
        self.table.save()
        self.client.force_authenticate(self.staff)

        first = self.client.post(
            "/api/admin/billing/",
            {"reserv_id": str(reservation.id)},
            format="json",
        )
        second = self.client.post(
            "/api/admin/billing/",
            {"reserv_id": str(reservation.id)},
            format="json",
        )

        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(FinalBill.objects.filter(user=reservation).count(), 1)
        reservation.refresh_from_db()
        self.table.refresh_from_db()
        self.assertTrue(reservation.billing)
        self.assertFalse(self.table.is_reserved)

    def test_non_staff_cannot_bill(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(
            "/api/admin/billing/",
            {"reserv_id": "1"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_billing_unknown_reservation_returns_not_found(self):
        self.client.force_authenticate(self.staff)
        response = self.client.post(
            "/api/admin/billing/",
            {"reserv_id": "999999"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_billing_rejects_negative_and_non_numeric_id(self):
        self.client.force_authenticate(self.staff)
        for reserv_id in ("-1", "abc", "0"):
            with self.subTest(reserv_id=reserv_id):
                response = self.client.post(
                    "/api/admin/billing/",
                    {"reserv_id": reserv_id},
                    format="json",
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
