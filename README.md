# E-Commerce Product & Order Management System

**Author:** Bharath Chandra Rao Vemula  
**Student ID:** CGH4539  
**Batch:** PFS-69  
**Project Type:** Solo Console Application (Python + MySQL + JSON Dual Storage)

---

## 1. Overview

A menu-driven console application for managing an e-commerce store's product catalog, customer directory, order lifecycle, stock validation, and business reports.

The application uses a **Dual Storage Architecture**:
- **MySQL (`ecommerce_db`)** as the primary relational database (`products`, `customers`, `orders`, `order_items`) via `mysql-connector-python`.
- **JSON Persistence (`data/products.json`, `data/customers.json`, `data/orders.json`)** synchronized automatically on every write operation, and acting as an automatic fallback whenever MySQL is not configured or unavailable.

---

## 2. Project Structure

```text
ecommerce-order-management/
├── README.md
├── .gitignore
├── requirements.txt
├── main.py
├── config/
│   └── db_config.example.json
├── database/
│   └── schema.sql
├── modules/
│   ├── __init__.py
│   ├── exceptions.py
│   ├── validators.py
│   ├── db_handler.py
│   ├── file_handler.py
│   ├── models.py
│   ├── product_manager.py
│   ├── customer_manager.py
│   ├── order_manager.py
│   └── report_manager.py
├── data/
│   ├── products.json
│   ├── customers.json
│   └── orders.json
├── tests/
│   └── test_system.py
└── screenshots/
    └── .gitkeep
```

---

## 3. Features Implemented

### Product Management
- Add new products with unique `product_id`, non-negative `price`, and non-negative `stock_quantity`.
- View all products in a formatted console table.
- Case-insensitive search by Product ID, name, or category.
- Update product name, category, price, or stock quantity.
- Remove products (protected if referenced by existing orders).
- View stock levels across the catalog.

### Customer Management
- Register customers with unique `customer_id`, unique validated `email`, 10-digit Indian mobile number (`6-9` start), and `address`.
- View all registered customers.
- Case-insensitive search by Customer ID, name, email, or mobile number.
- Update customer details.

### Order Management
- Create `Pending` orders for existing customers.
- Add products, update quantities, and remove products on `Pending` orders with real-time stock checks.
- View itemized order details (line items, unit price, subtotals, total amount, status, and timestamp).
- **Confirm Order:** Validates non-empty order and stock availability for all items, deducts product stock atomically, and updates status to `Confirmed`.
- **Cancel Order:** Restores product stock if the order was `Confirmed`, or marks `Pending` orders as `Cancelled` without modifying stock.

### Reports & Analytics
- Product Inventory Report (stock levels, item value, total units, and total inventory value).
- Low-Stock Products Report (`stock_quantity <= 5` or a custom threshold).
- Customer Order History (all orders placed by a specific `customer_id`).
- Total Orders Count.
- Total Sales (sum of `total_amount` for `Confirmed` orders only).
- Order Status Summary (`Pending`, `Confirmed`, and `Cancelled` counts).

---

## 4. Setup & Running Instructions

### Option A: Run Immediately (JSON Fallback Mode)
No external setup is required if MySQL is not configured:

```bash
python main.py
```

### Option B: Run with MySQL (`ecommerce_db`)
1. Install the MySQL driver:
   ```bash
   pip install -r requirements.txt
   ```
2. Create the database and tables using `database/schema.sql` in MySQL:
   ```sql
   SOURCE database/schema.sql;
   ```
3. Copy `config/db_config.example.json` to `config/db_config.json` and update it with your local MySQL credentials (never commit `config/db_config.json` to GitHub):
   ```json
   {
       "host": "localhost",
       "port": 3306,
       "user": "root",
       "password": "your_mysql_password",
       "database": "ecommerce_db"
   }
   ```
4. Launch the application:
   ```bash
   python main.py
   ```
   If the MySQL tables are empty on first launch, the application automatically seeds them from `data/*.json` and keeps JSON files synced on every write.

---

## 5. Running Automated Tests

Run the automated test suite from inside `ecommerce-order-management/`:

```bash
python tests/test_system.py
```

---

## 6. Security & Data Rules
- Database credentials are loaded from `config/db_config.json`, which is excluded in `.gitignore`.
- Passwords are never hardcoded in source code.
- Input validation and custom exception handling (`EcommerceError` hierarchy) prevent crashes on invalid input or unavailable database connections.
