# E-Commerce Product & Order Management System

**Author:** Bharath Chandra Rao Vemula  
**Student ID:** CGH4539  
**Batch:** PFS-69  
**Project Type:** Solo Console Application (Core Python + JSON Persistence)

---

## 1. Overview

A menu-driven console application for managing an e-commerce store's product catalog, customer directory, order lifecycle, stock validation, and business reports.

All records are persisted in JSON files inside `data/` (`data/products.json`, `data/customers.json`, and `data/orders.json`) using only the Python Standard Library.

---

## 2. Project Structure

```text
ecommerce-order-management/
├── README.md
├── .gitignore
├── requirements.txt
├── main.py
├── modules/
│   ├── __init__.py
│   ├── exceptions.py
│   ├── validators.py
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

## 4. Running the Application

No external libraries or database servers are required. From inside `ecommerce-order-management/`:

```bash
python main.py
```

---

## 5. Running Automated Tests

Run the automated test suite from inside `ecommerce-order-management/`:

```bash
python tests/test_system.py
```

---

## 6. Validation & Error Handling
- Regular-expression validation (`re`) for IDs, emails, and 10-digit Indian mobile numbers.
- Custom exception hierarchy (`EcommerceError`) and `try`/`except` handling prevent crashes on invalid input or missing records.
