# 🍋 Little Lemon API

<div align="center">

**A Django REST Framework API for the Little Lemon restaurant**

[![Django CI](https://github.com/deba-pradhan/little-lemon-api/actions/workflows/django.yml/badge.svg)](https://github.com/deba-pradhan/little-lemon-api/actions/workflows/django.yml)
[![Django](https://img.shields.io/badge/Django-6.1.1-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![DRF](https://img.shields.io/badge/DRF-3.18-A30000?logo=django&logoColor=white)](https://www.django-rest-framework.org/)

*Menu management, table reservations, billing, JWT authentication, and role-based staff access.*

</div>

---

## ✨ Features

- **Restaurant menu** — browse, search, filter, paginate, and order menu items
- **Category management** — organize dishes by category
- **Table reservations** — reserve an available table with a validated menu order
- **Billing workflow** — staff can review unbilled reservations and close bills
- **Secure authentication** — session login, Token authentication, Djoser, and JWT
- **Role permissions** — protected admin and staff operations
- **API throttling** — different request limits for menu and other resources
- **Automated tests** — serializer, authentication, authorization, reservation, and billing coverage

---

## 🧰 Tech Stack

| Technology | Purpose |
| --- | --- |
| **Python 3.12** | Application runtime |
| **Django 6.1** | Web framework and ORM |
| **Django REST Framework** | REST API and serializers |
| **Djoser** | Authentication and user endpoints |
| **Simple JWT** | Access and refresh token support |
| **Bleach** | Input/output sanitization |
| **SQLite** | Local development database |
| **GitHub Actions** | Continuous integration |

---

## 🚀 Quick Start

### 1. Clone and enter the project

```bash
git clone https://github.com/deba-pradhan/little-lemon-api.git
cd little-lemon-api
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

On Windows:

```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Prepare the database

```bash
python manage.py migrate
python manage.py createsuperuser
```

### 5. Start the server

```bash
python manage.py runserver
```

The API will be available at `http://127.0.0.1:8000/`.

---

## 🔐 Authentication

The API supports:

- Session authentication
- DRF token authentication
- Djoser authentication routes
- JWT access and refresh tokens

Example JWT login:

```bash
curl -X POST http://127.0.0.1:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username":"your_username","password":"your_password"}'
```

Use the returned access token in subsequent requests:

```bash
curl http://127.0.0.1:8000/api/reservation-api-post/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

JWT refresh and blacklist routes are also available at:

- `POST /api/token/refresh/`
- `POST /api/token/blacklist/`

---

## 🗺️ API Reference

Base URL: `http://127.0.0.1:8000`

| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/api/login/` | Public | Session login |
| `GET` | `/api/menu-items/` | Public | List and filter menu items |
| `POST` | `/api/menu-items/` | Admin | Create menu items |
| `GET` | `/api/menu-items/<id>` | Admin | Retrieve an item |
| `DELETE` | `/api/menu-items/<id>` | Admin | Delete an item |
| `GET`, `POST` | `/api/category/` | Admin | Manage categories |
| `POST` | `/api/reservation-api-post/` | Authenticated | Reserve a table and create an order |
| `GET` | `/api/admin/billing/` | Staff | List unbilled reservations |
| `POST` | `/api/admin/billing/` | Staff | Create a final bill |
| `POST` | `/api/manager/manage/` | Admin | Add a user to the Manager group |
| `POST` | `/api/auth-token-create/` | Public | Create a DRF auth token |
| `POST` | `/api/token/` | Public | Obtain JWT tokens |
| `POST` | `/api/token/refresh/` | Public | Refresh an access token |
| `POST` | `/api/token/blacklist/` | Public | Blacklist a refresh token |

Djoser authentication routes are mounted under `/auth/`.

---

## 🍽️ Menu Filters

The menu endpoint supports query parameters:

| Parameter | Example | Description |
| --- | --- | --- |
| `category` | `?category=Dinner` | Filter by category title |
| `price` | `?price=20.00` | Filter by exact price |
| `search` | `?search=di` | Start-with category search |
| `q` | `?q=risotto` | Search title or category slug |
| `ordering` | `?ordering=reversed__price` | Sort by descending price |
| `ordering` | `?ordering=reversed__stock` | Sort by descending inventory |
| `ordering` | `?ordering=reversed__title` | Sort by descending title |
| `perpage` | `?perpage=10` | Items per page (maximum: 30) |
| `page` | `?page=2` | Page number |

Example:

```bash
curl "http://127.0.0.1:8000/api/menu-items/?category=Dinner&ordering=reversed__price&perpage=5"
```

---

## 🪑 Create a Reservation

Send an authenticated `POST` request to `/api/reservation-api-post/`:

```bash
curl -X POST http://127.0.0.1:8000/api/reservation-api-post/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -d '{
    "table-no": 7,
    "menuList": {
      "orders": [
        {"item_id": 1, "quantity": 2},
        {"item_id": 3, "quantity": 1}
      ]
    }
  }'
```

Reservations:

- require an authenticated user
- accept quantities from `1` through `10`
- calculate the bill from server-side menu prices
- reject unknown items and tables
- reject tables that are already reserved

---

## 💳 Billing

Staff users can inspect unbilled reservations:

```bash
curl http://127.0.0.1:8000/api/admin/billing/ \
  -H "Authorization: Bearer STAFF_ACCESS_TOKEN"
```

Then create a final bill:

```bash
curl -X POST http://127.0.0.1:8000/api/admin/billing/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer STAFF_ACCESS_TOKEN" \
  -d '{"reserv_id": 1}'
```

Billing closes the reservation and makes the table available again.

---

## 🧪 Testing

Run the complete Django test suite:

```bash
python manage.py test
```

Run focused app tests:

```bash
python manage.py test little_lemon_app
```

The CI workflow runs the test suite on Python 3.12 for pushes and pull requests to `main`.

---

## 🗂️ Project Structure

```text
little-lemon-api/
├── little_lemon_api/          # Django project settings and root routes
├── little_lemon_app/          # Models, serializers, views, permissions, and tests
│   ├── migrations/
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   ├── urls.py
│   └── tests.py
├── .github/workflows/         # Django CI workflow
├── manage.py
└── requirements.txt
```

---

## 🛠️ Django Admin

Open `http://127.0.0.1:8000/admin/` with a superuser account to manage:

- categories
- menu items
- tables
- reservations
- final bills
- users and groups

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Make your changes and add tests
4. Run `python manage.py test`
5. Commit and open a pull request

---

## 📄 License

This project is available for educational and development use.
