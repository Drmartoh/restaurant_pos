# POS & Inventory Management System

Production-ready Point of Sale and Inventory for a single shop. Built with Django 5+, SQLite (default) or PostgreSQL, HTMX, and Tailwind CSS.

## Features

- **POS**: Fast sales with barcode scan, keyboard-only, touch; HTMX cart updates; multiple payment methods (Cash, M-Pesa placeholder); printable receipt.
- **Products**: Categories, products, variants (SKU, barcode, price, optional expiry); product images; minimum stock level.
- **Inventory**: All stock changes via `StockTransaction` only (no direct stock field). Running balance, low-stock alerts.
- **Sales**: Sale/SaleItem; discounts; tax/VAT; complete sale deducts stock through inventory service.
- **Reports**: Daily sales, monthly summary, stock valuation, fast/slow moving.
- **Accounts**: Custom User (UUID), roles **Admin** / **Cashier**, permissions; Admin can perform CRUD (products, inventory, users) via Django admin and in-app User management; Cashier can use POS, sales, view products and reports.

## Tech stack

- Python 3.11+, Django 5+, **SQLite by default** (optional PostgreSQL)
- Django Templates + HTMX, Tailwind CSS (CDN in base; optional local build)
- Responsive (desktop, tablet, mobile); runnable locally and on PythonAnywhere

## Setup

### Local

1. Create and activate a venv, then:
   ```bash
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and set `SECRET_KEY`. **Database:** leave `DATABASE_URL` unset to use **SQLite** (default); or set it for PostgreSQL.
   ```
   DEBUG=True
   SECRET_KEY=your-secret-key
   ALLOWED_HOSTS=localhost,127.0.0.1
   ```
3. Create DB and run migrations:
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```
4. **Production admin account** (first-time setup):
   ```bash
   python manage.py createsuperuser
   ```
   Enter username, email (optional), and password. This creates an **Admin** user who can access Django admin (`/admin/`) and the in-app **Users** section to create and manage other users.
5. (Optional) Load sample data:
   ```bash
   python manage.py seed_data
   ```
   Creates demo user `demo` / `demo123` (Admin) and `cashier` / `cashier123` (Cashier), plus sample products and stock.
6. Run server:
   ```bash
   python manage.py runserver
   ```
7. Open `/accounts/login/`, then POS at `/`.

### Roles and permissions

| Role    | POS / Sales | Products (view) | Inventory | Reports | Users | Django admin (/admin/) |
|--------|-------------|------------------|-----------|---------|-------|-------------------------|
| Admin  | ✓           | ✓                | ✓         | ✓       | ✓ CRUD | ✓ (CRUD products, categories, stock, users) |
| Cashier| ✓           | ✓                | —         | ✓       | —     | —                        |

- **Admin**: Full access; can create/edit users in **Users** (nav) or in Django admin; can manage products, categories, variants, and stock in Django admin.
- **Cashier**: Can run POS, view sales history and receipts, view products and reports; cannot access Inventory, Users, or Django admin.

### Deploy to PythonAnywhere

1. **Push to GitHub** (see below), then on PythonAnywhere:
2. Clone your repo: `git clone https://github.com/YOUR_USERNAME/shop_pos.git`
3. Create a virtualenv in the project: `python -m venv venv` then `source venv/bin/activate` (or `venv\Scripts\activate` on Windows).
4. `pip install -r requirements.txt`
5. Copy `.env.example` to `.env` and set `SECRET_KEY`, `DATABASE_URL` (use PythonAnywhere MySQL or PostgreSQL), and `ALLOWED_HOSTS=yourusername.pythonanywhere.com`.
6. `python manage.py migrate` and `python manage.py createsuperuser` (and optionally `python manage.py seed_data`).
7. In the Web tab: set **WSGI configuration file** to your project’s `pos/wsgi.py` (or create one that points to `pos.wsgi.application`) and set `DJANGO_SETTINGS_MODULE=pos.settings`.
8. Reload the web app.

## Core rules

1. **Stock is never updated directly.** All inventory changes go through `StockTransaction`; use `inventory.services` (`record_stock_in`, `record_stock_out`, `record_stock_adjustment`).
2. Business logic lives in `services.py` (e.g. `sales.services`, `inventory.services`).
3. Django signals only when necessary; favour explicit service calls.

## Project layout

- `accounts` – Custom User, roles (Admin/Cashier), permissions, login/logout, User management (Admin only)
- `products` – Category, Product, ProductImage, ProductVariant
- `inventory` – StockTransaction; services for balance and recording movements
- `sales` – Sale, SaleItem; POS views and HTMX cart; receipt; services to complete sale and deduct stock
- `reports` – Daily/monthly sales, stock valuation, fast/slow moving
- `templates/` – Base, POS, cart partials, receipt, reports, inventory, products

## License

MIT.
