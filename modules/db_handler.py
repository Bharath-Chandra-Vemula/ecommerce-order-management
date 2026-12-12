"""MySQL database handler with automatic fallback support for JSON-only mode."""

import json
import os
from modules.exceptions import DatabaseError

try:
    import mysql.connector
    MYSQL_DRIVER_AVAILABLE = True
except ImportError:
    mysql = None
    MYSQL_DRIVER_AVAILABLE = False


class DBHandler:
    """Handles MySQL connections, schema setup, CRUD operations, and SQL reports."""

    def __init__(self, config_path=None):
        if config_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            config_path = os.path.join(base_dir, "config", "db_config.json")
        self.__config_path = config_path
        self.__config = None
        self.__connected = False
        self.__status_message = "Not initialized"
        self.connect_and_initialize()

    def is_connected(self):
        """Return True when MySQL is configured, reachable, and initialized."""
        return self.__connected

    def get_status_message(self):
        """Return human-readable connection status for the console UI."""
        return self.__status_message

    def get_config_path(self):
        """Return the expected db_config.json path."""
        return self.__config_path

    def __load_config(self):
        """Load MySQL credentials from config/db_config.json without hardcoding passwords."""
        if not os.path.exists(self.__config_path):
            self.__status_message = (
                "config/db_config.json not found; running in JSON fallback mode."
            )
            return None
        try:
            with open(self.__config_path, "r", encoding="utf-8") as file_obj:
                cfg = json.load(file_obj)
        except (OSError, json.JSONDecodeError) as exc:
            self.__status_message = f"Failed to read db_config.json ({exc}); using JSON fallback mode."
            return None

        required_keys = ("host", "user", "password", "database")
        for key in required_keys:
            if key not in cfg or not str(cfg[key]).strip():
                self.__status_message = (
                    f"Missing '{key}' in db_config.json; using JSON fallback mode."
                )
                return None

        if cfg["password"] == "YOUR_MYSQL_PASSWORD_HERE":
            self.__status_message = (
                "Placeholder password in db_config.json; using JSON fallback mode."
            )
            return None

        return {
            "host": str(cfg["host"]).strip(),
            "port": int(cfg.get("port", 3306)),
            "user": str(cfg["user"]).strip(),
            "password": str(cfg["password"]),
            "database": str(cfg["database"]).strip(),
        }

    def __get_server_connection(self, include_database=True):
        """Open a raw MySQL connection using loaded configuration."""
        if not MYSQL_DRIVER_AVAILABLE:
            raise DatabaseError("mysql-connector-python is not installed.")
        if self.__config is None:
            raise DatabaseError("MySQL configuration is unavailable.")
        conn_params = {
            "host": self.__config["host"],
            "port": self.__config["port"],
            "user": self.__config["user"],
            "password": self.__config["password"],
            "connection_timeout": 5,
        }
        if include_database:
            conn_params["database"] = self.__config["database"]
        return mysql.connector.connect(**conn_params)

    def connect_and_initialize(self):
        """Attempt to connect to MySQL and ensure database and tables exist."""
        self.__connected = False
        if not MYSQL_DRIVER_AVAILABLE:
            self.__status_message = (
                "mysql-connector-python not installed; running in JSON fallback mode."
            )
            return False

        self.__config = self.__load_config()
        if self.__config is None:
            return False

        conn = None
        cursor = None
        try:
            conn = self.__get_server_connection(include_database=False)
            cursor = conn.cursor()
            db_name = self.__config["database"]
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}`")
            cursor.execute(f"USE `{db_name}`")

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS products (
                    product_id VARCHAR(20) PRIMARY KEY,
                    product_name VARCHAR(100) NOT NULL,
                    category VARCHAR(50) NOT NULL,
                    price DECIMAL(10,2) NOT NULL CHECK (price >= 0),
                    stock_quantity INT NOT NULL CHECK (stock_quantity >= 0)
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS customers (
                    customer_id VARCHAR(20) PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    email VARCHAR(100) NOT NULL UNIQUE,
                    mobile VARCHAR(15) NOT NULL,
                    address VARCHAR(255) NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS orders (
                    order_id VARCHAR(20) PRIMARY KEY,
                    customer_id VARCHAR(20) NOT NULL,
                    total_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00 CHECK (total_amount >= 0),
                    order_date DATETIME NOT NULL,
                    status VARCHAR(20) NOT NULL DEFAULT 'Pending'
                        CHECK (status IN ('Pending', 'Confirmed', 'Cancelled')),
                    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
                        ON UPDATE CASCADE
                        ON DELETE RESTRICT
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS order_items (
                    item_id INT AUTO_INCREMENT PRIMARY KEY,
                    order_id VARCHAR(20) NOT NULL,
                    product_id VARCHAR(20) NOT NULL,
                    quantity INT NOT NULL CHECK (quantity > 0),
                    unit_price DECIMAL(10,2) NOT NULL CHECK (unit_price >= 0),
                    FOREIGN KEY (order_id) REFERENCES orders(order_id)
                        ON DELETE CASCADE
                        ON UPDATE CASCADE,
                    FOREIGN KEY (product_id) REFERENCES products(product_id)
                        ON DELETE RESTRICT
                        ON UPDATE CASCADE
                )
                """
            )
            conn.commit()
            self.__connected = True
            self.__status_message = (
                f"Connected to MySQL database '{db_name}' on {self.__config['host']}:{self.__config['port']}."
            )
            return True
        except Exception as exc:
            self.__connected = False
            self.__status_message = (
                f"MySQL unavailable ({exc}); running in JSON fallback mode."
            )
            return False
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def fetch_all_products(self):
        """Fetch all products from MySQL."""
        if not self.__connected:
            return []
        conn = None
        cursor = None
        try:
            conn = self.__get_server_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT product_id, product_name, category,
                       ROUND(price, 2) AS price, stock_quantity
                FROM products
                ORDER BY product_id ASC
                """
            )
            rows = cursor.fetchall()
            for row in rows:
                row["price"] = float(row["price"])
                row["stock_quantity"] = int(row["stock_quantity"])
            return rows
        except Exception as exc:
            raise DatabaseError(f"Failed to fetch products from MySQL: {exc}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def insert_product(self, product_dict):
        """Insert a product record into MySQL."""
        if not self.__connected:
            return
        conn = None
        cursor = None
        try:
            conn = self.__get_server_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO products (product_id, product_name, category, price, stock_quantity)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    product_dict["product_id"],
                    product_dict["product_name"],
                    product_dict["category"],
                    product_dict["price"],
                    product_dict["stock_quantity"],
                ),
            )
            conn.commit()
        except Exception as exc:
            if conn is not None:
                conn.rollback()
            raise DatabaseError(f"Failed to insert product into MySQL: {exc}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def update_product(self, product_dict):
        """Update an existing product record in MySQL."""
        if not self.__connected:
            return
        conn = None
        cursor = None
        try:
            conn = self.__get_server_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE products
                SET product_name = %s, category = %s, price = %s, stock_quantity = %s
                WHERE product_id = %s
                """,
                (
                    product_dict["product_name"],
                    product_dict["category"],
                    product_dict["price"],
                    product_dict["stock_quantity"],
                    product_dict["product_id"],
                ),
            )
            conn.commit()
        except Exception as exc:
            if conn is not None:
                conn.rollback()
            raise DatabaseError(f"Failed to update product in MySQL: {exc}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def delete_product(self, product_id):
        """Delete a product from MySQL."""
        if not self.__connected:
            return
        conn = None
        cursor = None
        try:
            conn = self.__get_server_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM products WHERE product_id = %s", (product_id,))
            conn.commit()
        except Exception as exc:
            if conn is not None:
                conn.rollback()
            raise DatabaseError(f"Failed to delete product from MySQL: {exc}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def fetch_all_customers(self):
        """Fetch all customers from MySQL."""
        if not self.__connected:
            return []
        conn = None
        cursor = None
        try:
            conn = self.__get_server_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT customer_id, name, email, mobile, address
                FROM customers
                ORDER BY customer_id ASC
                """
            )
            return cursor.fetchall()
        except Exception as exc:
            raise DatabaseError(f"Failed to fetch customers from MySQL: {exc}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def insert_customer(self, customer_dict):
        """Insert a customer record into MySQL."""
        if not self.__connected:
            return
        conn = None
        cursor = None
        try:
            conn = self.__get_server_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO customers (customer_id, name, email, mobile, address)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    customer_dict["customer_id"],
                    customer_dict["name"],
                    customer_dict["email"],
                    customer_dict["mobile"],
                    customer_dict["address"],
                ),
            )
            conn.commit()
        except Exception as exc:
            if conn is not None:
                conn.rollback()
            raise DatabaseError(f"Failed to insert customer into MySQL: {exc}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def update_customer(self, customer_dict):
        """Update an existing customer record in MySQL."""
        if not self.__connected:
            return
        conn = None
        cursor = None
        try:
            conn = self.__get_server_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE customers
                SET name = %s, email = %s, mobile = %s, address = %s
                WHERE customer_id = %s
                """,
                (
                    customer_dict["name"],
                    customer_dict["email"],
                    customer_dict["mobile"],
                    customer_dict["address"],
                    customer_dict["customer_id"],
                ),
            )
            conn.commit()
        except Exception as exc:
            if conn is not None:
                conn.rollback()
            raise DatabaseError(f"Failed to update customer in MySQL: {exc}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def fetch_all_orders(self):
        """Fetch all orders and their order_items from MySQL using LEFT JOIN."""
        if not self.__connected:
            return []
        conn = None
        cursor = None
        try:
            conn = self.__get_server_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT o.order_id, o.customer_id, ROUND(o.total_amount, 2) AS total_amount,
                       o.order_date, o.status,
                       oi.product_id, oi.quantity, ROUND(oi.unit_price, 2) AS unit_price,
                       p.product_name
                FROM orders o
                LEFT JOIN order_items oi ON o.order_id = oi.order_id
                LEFT JOIN products p ON oi.product_id = p.product_id
                ORDER BY o.order_date ASC, o.order_id ASC, oi.item_id ASC
                """
            )
            rows = cursor.fetchall()
            grouped = {}
            ordered_ids = []
            for row in rows:
                oid = row["order_id"]
                if oid not in grouped:
                    order_dt = row["order_date"]
                    if hasattr(order_dt, "strftime"):
                        order_dt_str = order_dt.strftime("%Y-%m-%d %H:%M:%S")
                    else:
                        order_dt_str = str(order_dt)
                    grouped[oid] = {
                        "order_id": oid,
                        "customer_id": row["customer_id"],
                        "products": [],
                        "quantities": {},
                        "total_amount": float(row["total_amount"]),
                        "order_date": order_dt_str,
                        "status": row["status"],
                    }
                    ordered_ids.append(oid)
                if row["product_id"] is not None:
                    pid = row["product_id"]
                    grouped[oid]["products"].append(
                        {
                            "product_id": pid,
                            "product_name": row["product_name"] or pid,
                            "unit_price": float(row["unit_price"]),
                        }
                    )
                    grouped[oid]["quantities"][pid] = int(row["quantity"])
            return [grouped[oid] for oid in ordered_ids]
        except Exception as exc:
            raise DatabaseError(f"Failed to fetch orders from MySQL: {exc}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def save_order(self, order_dict):
        """Insert or update an order and its line items in a single MySQL transaction."""
        if not self.__connected:
            return
        conn = None
        cursor = None
        try:
            conn = self.__get_server_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT order_id FROM orders WHERE order_id = %s",
                (order_dict["order_id"],),
            )
            exists = cursor.fetchone()
            if exists:
                cursor.execute(
                    """
                    UPDATE orders
                    SET customer_id = %s, total_amount = %s, order_date = %s, status = %s
                    WHERE order_id = %s
                    """,
                    (
                        order_dict["customer_id"],
                        order_dict["total_amount"],
                        order_dict["order_date"],
                        order_dict["status"],
                        order_dict["order_id"],
                    ),
                )
                cursor.execute(
                    "DELETE FROM order_items WHERE order_id = %s",
                    (order_dict["order_id"],),
                )
            else:
                cursor.execute(
                    """
                    INSERT INTO orders (order_id, customer_id, total_amount, order_date, status)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        order_dict["order_id"],
                        order_dict["customer_id"],
                        order_dict["total_amount"],
                        order_dict["order_date"],
                        order_dict["status"],
                    ),
                )

            quantities = order_dict.get("quantities", {})
            for item in order_dict.get("products", []):
                pid = item["product_id"]
                qty = int(quantities.get(pid, 0))
                if qty > 0:
                    cursor.execute(
                        """
                        INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (order_dict["order_id"], pid, qty, item["unit_price"]),
                    )
            conn.commit()
        except Exception as exc:
            if conn is not None:
                conn.rollback()
            raise DatabaseError(f"Failed to save order in MySQL: {exc}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def update_order_status_and_stock(self, order_dict, stock_updates):
        """Atomically update order status and product stock quantities in MySQL."""
        if not self.__connected:
            return
        conn = None
        cursor = None
        try:
            conn = self.__get_server_connection()
            cursor = conn.cursor()
            for pid, new_stock in stock_updates.items():
                cursor.execute(
                    "UPDATE products SET stock_quantity = %s WHERE product_id = %s",
                    (new_stock, pid),
                )
            cursor.execute(
                "UPDATE orders SET status = %s, total_amount = %s WHERE order_id = %s",
                (
                    order_dict["status"],
                    order_dict["total_amount"],
                    order_dict["order_id"],
                ),
            )
            conn.commit()
        except Exception as exc:
            if conn is not None:
                conn.rollback()
            raise DatabaseError(f"Failed to update order status/stock in MySQL: {exc}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def sync_seed_to_mysql(self, products_data, customers_data, orders_data):
        """Seed MySQL tables from JSON data when MySQL tables are completely empty."""
        if not self.__connected:
            return False
        conn = None
        cursor = None
        try:
            conn = self.__get_server_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM products")
            p_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM customers")
            c_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM orders")
            o_count = cursor.fetchone()[0]

            if p_count > 0 or c_count > 0 or o_count > 0:
                return False

            for prod in products_data:
                cursor.execute(
                    """
                    INSERT INTO products (product_id, product_name, category, price, stock_quantity)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        prod["product_id"],
                        prod["product_name"],
                        prod["category"],
                        prod["price"],
                        prod["stock_quantity"],
                    ),
                )
            for cust in customers_data:
                cursor.execute(
                    """
                    INSERT INTO customers (customer_id, name, email, mobile, address)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        cust["customer_id"],
                        cust["name"],
                        cust["email"],
                        cust["mobile"],
                        cust["address"],
                    ),
                )
            for order in orders_data:
                cursor.execute(
                    """
                    INSERT INTO orders (order_id, customer_id, total_amount, order_date, status)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        order["order_id"],
                        order["customer_id"],
                        order["total_amount"],
                        order["order_date"],
                        order["status"],
                    ),
                )
                quantities = order.get("quantities", {})
                for item in order.get("products", []):
                    pid = item["product_id"]
                    qty = int(quantities.get(pid, 0))
                    if qty > 0:
                        cursor.execute(
                            """
                            INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                            VALUES (%s, %s, %s, %s)
                            """,
                            (order["order_id"], pid, qty, item["unit_price"]),
                        )
            conn.commit()
            return True
        except Exception as exc:
            if conn is not None:
                conn.rollback()
            raise DatabaseError(f"Failed to seed MySQL from JSON data: {exc}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def get_inventory_report_sql(self):
        """Run inventory valuation SQL query using ROUND and SUM."""
        if not self.__connected:
            return None
        conn = None
        cursor = None
        try:
            conn = self.__get_server_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT product_id, product_name, category,
                       ROUND(price, 2) AS price,
                       stock_quantity,
                       ROUND(price * stock_quantity, 2) AS stock_value,
                       CASE
                           WHEN stock_quantity = 0 THEN 'Out of Stock'
                           WHEN stock_quantity <= 5 THEN 'Low Stock'
                           ELSE 'In Stock'
                       END AS stock_status
                FROM products
                ORDER BY product_id ASC
                """
            )
            items = cursor.fetchall()
            for row in items:
                row["price"] = float(row["price"])
                row["stock_quantity"] = int(row["stock_quantity"])
                row["stock_value"] = float(row["stock_value"])

            cursor.execute(
                """
                SELECT COUNT(*) AS total_products,
                       IFNULL(SUM(stock_quantity), 0) AS total_units,
                       ROUND(IFNULL(SUM(price * stock_quantity), 0), 2) AS total_value
                FROM products
                """
            )
            summary = cursor.fetchone()
            return {
                "items": items,
                "total_products": int(summary["total_products"]),
                "total_units": int(summary["total_units"]),
                "total_value": float(summary["total_value"]),
            }
        except Exception as exc:
            raise DatabaseError(f"Failed to generate inventory report from MySQL: {exc}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def get_low_stock_report_sql(self, threshold=5):
        """Fetch products whose stock_quantity is at or below threshold."""
        if not self.__connected:
            return None
        conn = None
        cursor = None
        try:
            conn = self.__get_server_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT product_id, product_name, category,
                       ROUND(price, 2) AS price, stock_quantity
                FROM products
                WHERE stock_quantity <= %s
                ORDER BY stock_quantity ASC, product_id ASC
                """,
                (threshold,),
            )
            rows = cursor.fetchall()
            for row in rows:
                row["price"] = float(row["price"])
                row["stock_quantity"] = int(row["stock_quantity"])
            return rows
        except Exception as exc:
            raise DatabaseError(f"Failed to fetch low-stock report from MySQL: {exc}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def get_customer_order_history_sql(self, customer_id):
        """Fetch customer order history using INNER JOIN and CONCAT."""
        if not self.__connected:
            return None
        conn = None
        cursor = None
        try:
            conn = self.__get_server_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT o.order_id, o.customer_id,
                       CONCAT(c.name, ' (', c.customer_id, ')') AS customer_label,
                       ROUND(o.total_amount, 2) AS total_amount,
                       o.order_date, o.status,
                       IFNULL(SUM(oi.quantity), 0) AS total_items
                FROM orders o
                INNER JOIN customers c ON o.customer_id = c.customer_id
                LEFT JOIN order_items oi ON o.order_id = oi.order_id
                WHERE UPPER(o.customer_id) = UPPER(%s)
                GROUP BY o.order_id, o.customer_id, c.name, c.customer_id,
                         o.total_amount, o.order_date, o.status
                ORDER BY o.order_date DESC, o.order_id DESC
                """,
                (customer_id,),
            )
            rows = cursor.fetchall()
            for row in rows:
                row["total_amount"] = float(row["total_amount"])
                row["total_items"] = int(row["total_items"])
                if hasattr(row["order_date"], "strftime"):
                    row["order_date"] = row["order_date"].strftime("%Y-%m-%d %H:%M:%S")
                else:
                    row["order_date"] = str(row["order_date"])
            return rows
        except Exception as exc:
            raise DatabaseError(f"Failed to fetch customer order history from MySQL: {exc}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def get_order_status_summary_sql(self):
        """Count orders grouped by status using GROUP BY."""
        if not self.__connected:
            return None
        conn = None
        cursor = None
        try:
            conn = self.__get_server_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT status,
                       COUNT(*) AS order_count,
                       ROUND(IFNULL(SUM(total_amount), 0), 2) AS total_value
                FROM orders
                GROUP BY status
                ORDER BY status ASC
                """
            )
            rows = cursor.fetchall()
            summary = {"Pending": 0, "Confirmed": 0, "Cancelled": 0}
            for row in rows:
                summary[row["status"]] = int(row["order_count"])
            return summary
        except Exception as exc:
            raise DatabaseError(f"Failed to fetch order status summary from MySQL: {exc}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def get_sales_totals_sql(self):
        """Compute total orders count and confirmed-only sales sum."""
        if not self.__connected:
            return None
        conn = None
        cursor = None
        try:
            conn = self.__get_server_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT COUNT(*) AS total_orders,
                       ROUND(IFNULL(SUM(CASE WHEN status = 'Confirmed' THEN total_amount ELSE 0 END), 0), 2) AS confirmed_sales,
                       ROUND(IFNULL(AVG(CASE WHEN status = 'Confirmed' THEN total_amount ELSE NULL END), 0), 2) AS avg_confirmed_order
                FROM orders
                """
            )
            row = cursor.fetchone()
            return {
                "total_orders": int(row["total_orders"]),
                "total_sales": float(row["confirmed_sales"]),
                "avg_confirmed_order": float(row["avg_confirmed_order"]),
            }
        except Exception as exc:
            raise DatabaseError(f"Failed to compute sales totals from MySQL: {exc}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()
