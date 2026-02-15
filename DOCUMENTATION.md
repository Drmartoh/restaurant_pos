# Restaurant & Bar POS — System Documentation

This document describes how the **Restaurant & Bar POS and Inventory Management System** works and how to use every feature. It is intended for administrators, staff, and developers.

---

## Table of contents

1. [Introduction](#1-introduction)
2. [Technology stack](#2-technology-stack)
3. [System architecture](#3-system-architecture)
4. [User roles and permissions](#4-user-roles-and-permissions)
5. [Getting started](#5-getting-started)
6. [Login, terms of use, and first-time experience](#6-login-terms-of-use-and-first-time-experience)
7. [Navigation and layout](#7-navigation-and-layout)
8. [Dashboard](#8-dashboard)
9. [Point of Sale (POS)](#9-point-of-sale-pos)
10. [Sales history](#10-sales-history)
11. [Orders (dine-in / menu link)](#11-orders-dine-in--menu-link)
12. [Products and categories](#12-products-and-categories)
13. [Inventory](#13-inventory)
14. [Reports](#14-reports)
15. [Expenses](#15-expenses)
16. [Quick Menu (customer-facing menu)](#16-quick-menu-customer-facing-menu)
17. [Customer menu (public)](#17-customer-menu-public)
18. [Restaurant settings](#18-restaurant-settings)
19. [Activity logs](#19-activity-logs)
20. [Notifications](#20-notifications)
21. [User management](#21-user-management)
22. [Waiter portal](#22-waiter-portal)
23. [Theme and accessibility](#23-theme-and-accessibility)
24. [Deployment and configuration](#24-deployment-and-configuration)

---

## 1. Introduction

The system is a **Point of Sale (POS) and Inventory Management** application for a single restaurant or bar. It supports:

- **Counter sales**: Staff ring up items at the POS, apply discounts, choose payment method (Cash, M-Pesa, Card, etc.), and print receipts.
- **Customer orders**: Customers can browse a digital menu (via QR code or link), add items to a cart, place an order, and pay; staff see orders in **Orders**, update status, assign waiters, and can convert an order to a completed sale.
- **Inventory**: All stock changes are recorded as transactions (stock in, stock out, adjustments). Stock is never edited directly; completing a sale automatically deducts stock.
- **Reports**: Daily and monthly sales, stock valuation, and fast/slow moving items.
- **Expenses**: Record and track business expenses (Admin only).
- **Multi-role access**: **Admin**, **Cashier**, and **Waiter** roles with different permissions.

The application is **responsive** (works on desktop, tablet, and mobile) and uses a **collapsible side panel** for navigation. First-time users see **terms of use** and an **in-app tour**; feature **hints** appear when they click menu links for the first time.

---

## 2. Technology stack

- **Backend**: Python 3.11+, Django 5+
- **Database**: SQLite by default; optional PostgreSQL via `DATABASE_URL`
- **Frontend**: Django templates, HTMX (for dynamic cart and partial updates), Tailwind CSS (CDN)
- **Auth**: Django authentication; custom User model with UUID and roles
- **Media**: Uploaded files (logos, product images, menu photos) stored in `MEDIA_ROOT`; served at `MEDIA_URL` in DEBUG

---

## 3. System architecture

### URL structure

| Path prefix   | App      | Purpose |
|---------------|----------|---------|
| `/admin/`     | Django   | Django admin (products, categories, stock, users) — Admin only |
| `/`           | sales    | Redirects; POS at `/sales/` |
| `/core/`      | core     | Dashboard, restaurant settings, logs, notifications, tour complete, menu items, waiter portal |
| `/accounts/`  | accounts | Login, logout, terms, terms accept, user management |
| `/products/`  | products | Product and category list, add/edit/delete, variants |
| `/inventory/` | inventory| Stock dashboard, stock in/out/adjust, low-stock alerts |
| `/sales/`     | sales    | POS, cart, complete sale, receipt, sales history, void; orders list/detail/status |
| `/reports/`   | reports  | Reports dashboard, daily sales, monthly summary, stock valuation, moving items |
| `/expenses/`  | expenses | Expense list and add (Admin only) |
| `/menu/`      | sales (menu) | Public customer menu: browse, cart, place order, pay, receipt, feedback, QR |

### Main Django apps

- **accounts**: Custom User (UUID, role, settings, terms_accepted_at), login/logout, terms flow, user CRUD.
- **core**: Restaurant settings (singleton), activity log, notifications, quick menu items, waiter portal, dashboard, in-app tour complete.
- **products**: Category, Product, ProductImage, ProductVariant (SKU, barcode, price, cost, expiry, prep time, menu discount).
- **inventory**: StockTransaction only; services for balance and recording movements (no direct stock field).
- **sales**: Sale, SaleItem (counter sales); Order, OrderItem (customer orders from menu); POS views, cart HTMX, receipt, void; menu views for public ordering.
- **reports**: Read-only report views (daily/monthly sales, stock valuation, moving).
- **expenses**: Expense model and list/add views (Admin only).

### Key business rules

1. **Stock is never updated directly.** All inventory changes go through `StockTransaction`; use `inventory.services` (e.g. `record_stock_in`, `record_stock_out`, `record_stock_adjustment`).
2. **Completing a sale** deducts stock via the sales/inventory service; **voiding a sale** restores stock.
3. Business logic lives in `services.py` modules (e.g. `sales.services`, `inventory.services`). Prefer explicit service calls over Django signals.

---

## 4. User roles and permissions

| Role     | POS / Sales | Products (view) | Inventory | Reports | Expenses | Quick Menu, Settings, Logs, Users | Django admin | Waiter portal |
|----------|-------------|------------------|-----------|---------|----------|-------------------------------------|--------------|----------------|
| **Admin**   | ✓           | ✓ (full in admin) | ✓         | ✓       | ✓        | ✓                                    | ✓            | Can access     |
| **Cashier**| ✓           | ✓ (view in-app)   | —         | ✓       | —        | —                                    | —            | —              |
| **Waiter** | —           | —                 | —         | ✓       | —        | —                                    | —            | ✓ (own portal) |

- **Admin**: Full access; can manage users in **Users** or Django admin; can manage products, categories, variants, and stock in Django admin; can void sales, manage expenses, quick menu, restaurant settings, activity logs, and notifications.
- **Cashier**: Can run POS, view sales history and receipts, view products and reports; cannot access Inventory, Users, Expenses, Settings, Logs, or Django admin.
- **Waiter**: After login is sent to **Waiter portal** (not dashboard). Can view own stats, submit service suggestions; cannot run POS or manage products/inventory/users.

Permissions are enforced via decorators (`@admin_required()`, `@permission_required("accounts.can_sell")`, etc.) and the custom User `has_perm` logic.

---

## 5. Getting started

### Initial setup

1. **Environment**: Create a virtualenv, install dependencies: `pip install -r requirements.txt`.
2. **Config**: Copy `.env.example` to `.env`. Set `SECRET_KEY`; optionally `DATABASE_URL` for PostgreSQL; set `ALLOWED_HOSTS` for your domain.
3. **Database**: Run `python manage.py migrate`.
4. **Admin user**: Run `python manage.py createsuperuser` (username, optional email, password). This creates an **Admin** user.
5. **Optional sample data**: `python manage.py seed_data` creates demo users and sample products/stock.
6. **Run server**: `python manage.py runserver`. Open `http://127.0.0.1:8000/`.

### First login

1. Go to **/accounts/login/** and sign in.
2. If the user has not accepted **terms of use**, they are redirected to the terms page. They must click **I Agree — Continue** before using the app.
3. **Waiters** are then sent to **Waiter portal**; **Admin** and **Cashier** are sent to **Dashboard**.
4. On first use, an **in-app tour** (Shepherd.js) runs automatically: Welcome → Dashboard → POS → Orders → Reports → Notifications → Finish. Clicking **Finish** marks the tour complete (saved in user settings and optionally in localStorage).
5. **Help** in the header replays the tour anytime. The first time a user clicks a **side-panel link**, a **hint popup** explains that section; after **Got it**, the link works normally (hints are remembered in localStorage).

---

## 6. Login, terms of use, and first-time experience

### Login

- **URL**: `/accounts/login/`.
- **Redirect after login**: If `terms_accepted_at` is null → terms page. Else: Waiter → Waiter portal; others → Dashboard.
- Each login is logged in the **activity log** and creates a **notification** for admins.

### Terms of use

- **URL**: `/accounts/terms/` (GET). Accept: `/accounts/terms/accept/` (POST).
- **Middleware**: `TermsAcceptanceMiddleware` redirects any authenticated user who has not accepted terms to `/accounts/terms/?next=...` (except for `/accounts/terms/`, `/accounts/logout/`, `/accounts/login/`, `/admin/`).
- **Content**: Shown from **Restaurant settings** → Terms of use (or a default text). User must click **I Agree — Continue**; `terms_accepted_at` is set and they are redirected to the app (or to a safe `next` URL; redirect to POST-only URLs like `/core/tour/complete/` is avoided to prevent 405).

### In-app tour and hints

- **Tour**: Runs once per user (unless they click **Help**). Steps: Welcome, Dashboard, POS/Portal, Orders, Reports, Notifications, Finish. On Finish, a POST is sent to `/core/tour/complete/` to set `user.settings['tour_completed'] = True`; localStorage can also be set so the tour does not loop if the redirect fails.
- **Feature hints**: Nav links have `data-hint-id` and `data-hint`. On first click (per link), a modal shows the hint text and **Got it**; after **Got it**, the hint is stored in localStorage and the navigation proceeds.

---

## 7. Navigation and layout

### Header

- **Menu button** (hamburger): Opens the **collapsible side panel**.
- **Help**: Starts the in-app tour.
- **Notifications** (Admin only): Bell icon with unread count; links to **Notifications** list.
- **Theme toggle**: Switches between light and dark mode (stored in localStorage).
- **User name**: Display only (truncated on small screens).
- **Logout**: POST to `/accounts/logout/`.

### Side panel (collapsible)

- **Opened by**: Menu button in header.
- **Closed by**: Close (✕) in panel, clicking the backdrop, or clicking any panel link (navigates and closes).
- **Content**: Brand/logo at top; then nav links with icons:
  - **Dashboard** (Admin/Cashier) or **My Portal** (Waiter)
  - **POS** (Admin/Cashier only)
  - **Orders**, **Sales**, **Products**, **Inventory**, **Reports**
  - **Expenses**, **Quick Menu**, **Settings**, **Logs**, **Users** (Admin only)
- **Responsive**: Panel slides in from the left; width up to 280px; on small screens a dark backdrop appears when open. Body scroll is disabled while the panel is open.

### Main content

- All app content (dashboard, POS, lists, forms) appears below the header in the main area. Max width is constrained (e.g. `max-w-7xl`) for readability.

---

## 8. Dashboard

- **URL**: `/core/` (name: `core:dashboard`).
- **Access**: Any authenticated user (Admin/Cashier after terms).
- **Content**:
  - **Today’s sales**: Sum of completed sales today and count of transactions.
  - **Recent orders**: Last 8 customer orders (from menu/counter) with order number, customer, total, status, date; link to view.
  - **Low stock**: Count of variants below minimum stock; link to reports/inventory.
- **Purpose**: Quick overview before starting the day or between tasks.

---

## 9. Point of Sale (POS)

- **URL**: `/sales/` (name: `sales:pos`).
- **Access**: Admin and Cashier (`can_sell`).

### How it works

1. **Current sale**: A **draft** sale is stored in the session (`current_sale_id`). If none exists, one is created; the POS page shows this sale’s cart and totals.
2. **Adding items**: By **variant ID** (click on product grid or HTMX POST with `variant_id`) or by **barcode** (scan or enter). Quantity can be set. Cart is updated via HTMX partials (`cart_items.html`, `cart_totals.html`).
3. **Cart**: List of line items with unit price, quantity, line total. Buttons to **increase/decrease quantity** or **remove** item (HTMX).
4. **Discount**: Optional **discount amount** applied to the whole sale (HTMX updates totals).
5. **Complete sale**: User selects **payment method** (Cash, M-Pesa, Card, STK Push, Other) and optionally a payment reference. On submit:
   - Sale is marked **Completed**, `completed_at` set, stock deducted via inventory service, receipt number shown.
   - Session `current_sale_id` is cleared.
   - Redirect to **Receipt** for that sale (printable).
6. **Receipt**: `/sales/receipt/<sale_id>/` — printable page with restaurant name, items, totals, payment method, cashier.

### Payment methods

- **Cash**, **M-Pesa**, **Card**, **STK Push (M-Pesa)** (e.g. for future API integration), **Other**.

### Products on POS

- Up to 200 active variants are loaded for the product grid; barcode lookup is by exact match on `ProductVariant.barcode`.

---

## 10. Sales history

- **URL**: `/sales/history/` (name: `sales:list`).
- **Access**: Admin and Cashier.
- **Content**: Table of completed and void sales — receipt number, date, status, total, payment method, cashier. **Filter by date**: From date and To date (GET); only sales with `completed_at` in that range are shown.
- **Actions**: **Receipt** link to print; **Void** (Admin only, for completed sales) — voids the sale and restores stock.

---

## 11. Orders (dine-in / menu link)

Customer orders placed from the **public menu** (or counter) appear here for staff to process.

- **List**: `/sales/orders/` — all orders; optional filter by status (Pending, Preparing, Ready, Served, Cancelled).
- **Detail**: `/sales/orders/<order_id>/` — customer name, table, items, total, status, waiter, estimated prep time. **Actions**:
  - **Update status**: Pending → Preparing → Ready → Served (or Cancelled).
  - **Assign waiter**: Link order to a waiter (for stats and feedback).
  - **Complete to sale**: Convert the order into a completed **Sale** (e.g. after payment); stock is deducted as for a normal sale.

Orders are created from the **customer menu** flow (`/menu/`): customer adds items to cart, places order, and can pay (or pay later); staff manage status and payment in this section.

---

## 12. Products and categories

- **Products list**: `/products/` — table of products with category, variant SKU, price. **Search**: GET `q` filters by product name, variant SKU, or barcode (case-insensitive).
- **Categories**: `/products/categories/` — list; Admin can add/edit/delete categories.
- **Add product**: `/products/add/` (Admin only in-app; Cashier can view list). Create product with name, category, description, minimum stock, variants (SKU, barcode, price, cost, expiry, prep time, menu discount).
- **Edit/delete product**: `/products/<pk>/edit/`, `/products/<pk>/delete/`. Variants can be added/edited/deleted under a product.
- **Django admin**: Full CRUD for Categories, Products, ProductImages, ProductVariants (and stock-related data) is available at `/admin/` for Admin users.

---

## 13. Inventory

- **URL**: `/inventory/` (dashboard), plus stock-in, stock-out, adjust, variant history, alerts.
- **Access**: Admin only (`can_manage_stock`).

### Concepts

- **No direct stock field.** Current stock is derived from **StockTransaction** records (running balance stored per transaction for performance).
- **Transaction types**: In, Out, Adjustment. **Source**: Sale, Purchase, Damage, Adjustment, Return.

### Views

- **Dashboard**: Overview and links to stock in/out/adjust and alerts.
- **Stock in**: Record quantity received (e.g. purchase); variant can be pre-selected via URL.
- **Stock out**: Record quantity removed (e.g. damage, wastage).
- **Stock adjust**: Adjust quantity to a specific level (difference is recorded as transaction).
- **Variant stock**: `/inventory/variant/<variant_id>/` — transaction history and current balance for one variant.
- **Low stock alerts**: List variants whose current balance is below the product’s `minimum_stock`.

All operations use `inventory.services` (e.g. `record_stock_in`, `record_stock_out`, `record_stock_adjustment`) so that transactions and balances stay consistent.

---

## 14. Reports

- **URL**: `/reports/` (dashboard with links to each report).
- **Access**: Admin, Cashier, Waiter (`can_view_reports`).

### Report types

1. **Daily sales** (`/reports/daily/`): Sales completed on a given date (default today). Optional GET `date` (YYYY-MM-DD). Table of sales and total/count.
2. **Monthly summary** (`/reports/monthly/`): Total sales and count for a month; breakdown by payment method. Year/month via GET.
3. **Stock valuation** (`/reports/stock-valuation/`): Current stock value (quantity × cost) per variant/product.
4. **Moving items** (`/reports/moving/`): Fast/slow moving items based on sale quantity in a period.

---

## 15. Expenses

- **URL**: `/expenses/` (list), `/expenses/add/` (add).
- **Access**: Admin only.
- **Model**: Date, category (e.g. Ingredients, Utilities, Rent), amount, description, recorded_by.
- **Use**: Track business expenses for basic P&amp;L or record-keeping.

---

## 16. Quick Menu (customer-facing menu)

Quick Menu items are what customers see on the **public menu** (`/menu/`). Each menu item has a name, price, optional discount, photo, category, and order; it can be linked to a **ProductVariant** (created automatically) so that when a customer orders, it ties into products and inventory.

- **List**: `/core/menu-items/` — all quick menu items; Admin can add, edit, delete.
- **Add/Edit**: Name, price, discount %, image, category, order, **is published** (if unchecked, item does not show on customer menu).
- **Delete**: Removes the menu item; if it had a linked variant, the associated product (and variant) is deleted.

---

## 17. Customer menu (public)

- **Base URL**: `/menu/`. No login required for browsing and ordering.
- **Flow**:
  1. **Menu** (`/menu/`): Browse published quick menu items by category; add to cart.
  2. **Cart** (`/menu/cart/`): Review items, update quantity, remove.
  3. **Checkout** (`/menu/checkout/`): Enter customer name, table number (optional).
  4. **Place order**: Order is created (Pending); optional payment step.
  5. **Confirm** (`/menu/confirm/<order_id>/`): Thank-you or status.
  6. **Pay** (`/menu/order/<order_id>/pay/`): Payment method (Cash, M-Pesa, Card, STK Push). STK Push requires API configuration in settings.
  7. **Receipt** (`/menu/receipt/<order_id>/`): Printable receipt for the order.
  8. **Feedback** (`/menu/feedback/<order_id>/`): Optional customer feedback.
  9. **QR** (`/menu/qr/`): Page that displays a QR code linking to the menu URL for table/printed use.

Staff see these orders in **Sales → Orders** and can update status, assign waiter, and complete to sale.

---

## 18. Restaurant settings

- **URL**: `/core/settings/restaurant/`.
- **Access**: Admin only.

**Editable fields**:

- **Name**, **Phone**, **Email**, **Address**, **Tagline** (e.g. for receipts).
- **Logo**: Image shown in header and side panel.
- **Favicon**: Browser tab icon (upload .ico or .png).
- **Terms of use**: Text shown on the terms page; leave blank to use the default terms.

Changes are saved to the singleton **RestaurantSettings** and logged in the activity log.

---

## 19. Activity logs

- **URL**: `/core/logs/`.
- **Access**: Admin only.

Lists **ActivityLog** entries: user, action (e.g. login, sale_completed, restaurant_updated), message, timestamp. Optional filters (e.g. by action or user). Used for audit and troubleshooting.

---

## 20. Notifications

- **URL**: `/core/notifications/`.
- **Access**: Admin only.

In-app **notifications** for admins: each significant event (e.g. login, sale completed, order created) creates a notification per admin. List shows message, link, read/unread. **Mark as read** (single or **Mark all read**). Unread count is shown in the header bell icon.

---

## 21. User management

- **URL**: `/accounts/users/` (list), add, edit, set password, toggle active.
- **Access**: Admin only.

- **List**: All users with username, role, status.
- **Add user**: Username, password, role (Admin, Cashier, Waiter).
- **Edit**: Change role, name, etc. (e.g. cannot demote sole admin).
- **Set password**: Force a new password for a user.
- **Toggle active**: Deactivate user (they can no longer log in); reactivate when needed.

---

## 22. Waiter portal

- **URL**: `/core/waiter/`.
- **Access**: Waiter role or Admin.

**Content**:

- **My orders / sales**: Orders assigned to this waiter; summary stats (e.g. sales attributed to waiter).
- **Date range filter**: Limit to a period.
- **Service suggestion**: Form to submit a suggestion (message). Submissions are read-only for the waiter; Admin can add notes in Django admin or future in-app UI.

Waiters do not have access to POS, Inventory, Users, Settings, or Expenses; they use this portal and Reports.

---

## 23. Theme and accessibility

- **Light/Dark mode**: Toggle in header. Preference is stored in **localStorage** (`pos-theme`). Applied on load via `data-theme` on the document.
- **CSS variables**: All main colors (background, card, border, accent, text, etc.) are defined in `:root` and `[data-theme="dark"]` in `base.html`, so the whole app respects the theme.
- **Responsive**: Layout and side panel are built to work on phones, tablets, and desktops. Touch-friendly buttons and spacing where appropriate.

---

## 24. Deployment and configuration

### Environment variables (.env)

- **SECRET_KEY**: Required; use a strong random value in production.
- **DEBUG**: Set to `False` in production.
- **ALLOWED_HOSTS**: Comma-separated list of allowed host names.
- **DATABASE_URL**: Optional; if set, PostgreSQL is used; otherwise SQLite (`db.sqlite3`).

### Static and media files

- In DEBUG, `static()` and `media()` URL patterns serve static and uploaded files. In production, serve `/static/` and `/media/` from your web server or CDN; set `STATIC_ROOT`, `MEDIA_ROOT`, and run `collectstatic`.

### Middleware order

Terms acceptance middleware runs after authentication so that authenticated users without `terms_accepted_at` are redirected to the terms page before accessing app views.

### Security

- Use HTTPS in production.
- Keep `SECRET_KEY` and `DATABASE_URL` secret; never commit `.env`.
- Restrict Django admin (`/admin/`) to Admin users; consider IP or VPN in high-security environments.

### PythonAnywhere (or similar)

- Clone repo, create venv, install requirements, set `.env`, run migrations, createsuperuser.
- Point WSGI to `pos.wsgi.application` and set `DJANGO_SETTINGS_MODULE=pos.settings`.
- Configure static/media and ALLOWED_HOSTS for your domain.

---

## Summary

This system provides:

- **Login** with **terms of use** and **first-time tour/hints**.
- **Collapsible side-panel navigation** and a **dashboard** with today’s sales, recent orders, and low-stock count.
- **POS** with cart (HTMX), discounts, multiple payment methods, receipt, and **sales history** with date filter and void (Admin).
- **Orders** from the customer menu: list, detail, status updates, assign waiter, complete to sale.
- **Products** (with search) and **categories**; **inventory** (stock in/out/adjust, alerts); **reports** (daily, monthly, stock valuation, moving).
- **Expenses** (Admin); **Quick Menu** for the public menu; **Restaurant settings** (name, logo, favicon, terms).
- **Activity logs** and **notifications** (Admin); **user management** (Admin); **waiter portal** for waiters.
- **Public customer menu** at `/menu/`: browse, cart, place order, pay, receipt, feedback, QR code.
- **Theme** (light/dark) and **responsive** layout.

For development and deeper customization, refer to the code in each app’s `models.py`, `views.py`, `services.py`, and `urls.py`, and to the templates in `templates/`.
