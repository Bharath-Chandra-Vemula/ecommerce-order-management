"""Console entry point for E-Commerce Product & Order Management System."""

import sys
from modules.customer_manager import CustomerManager
from modules.db_handler import DBHandler
from modules.exceptions import EcommerceError
from modules.file_handler import FileHandler
from modules.order_manager import OrderManager
from modules.product_manager import ProductManager
from modules.report_manager import ReportManager


def print_banner(db_handler):
    """Display application header and active storage mode."""
    mode = "MySQL + JSON Sync" if db_handler.is_connected() else "JSON Fallback Mode"
    print("\n" + "=" * 78)
    print("             E-COMMERCE PRODUCT & ORDER MANAGEMENT SYSTEM")
    print("  Author: Bharath Chandra Rao Vemula | ID: CGH4539 | Batch: PFS-69")
    print("=" * 78)
    print(f"Storage Mode : {mode}")
    print(f"Status       : {db_handler.get_status_message()}")
    print("=" * 78)


def prompt_optional(label, current_value):
    """Prompt for an optional field update; blank input keeps current_value."""
    raw = input(f"{label} [{current_value}] (Enter to keep): ").strip()
    return raw if raw else None


def display_products_table(products):
    """Print a formatted table of Product objects using f-strings."""
    if not products:
        print("\nNo products found.")
        return
    print("\n" + "-" * 78)
    print(
        f"{'ID':<8} {'Product Name':<28} {'Category':<16} "
        f"{'Price (INR)':>12} {'Stock':>8}"
    )
    print("-" * 78)
    for prod in products:
        name = prod.get_product_name()[:26]
        cat = prod.get_category()[:14]
        print(
            f"{prod.get_product_id():<8} {name:<28} {cat:<16} "
            f"{prod.get_price():>12.2f} {prod.get_stock_quantity():>8}"
        )
    print("-" * 78)


def display_customers_table(customers):
    """Print a formatted table of Customer objects using f-strings."""
    if not customers:
        print("\nNo customers found.")
        return
    print("\n" + "-" * 96)
    print(
        f"{'ID':<8} {'Name':<20} {'Email':<26} "
        f"{'Mobile':<12} {'Address':<26}"
    )
    print("-" * 96)
    for cust in customers:
        name = cust.get_name()[:18]
        email = cust.get_email()[:24]
        addr = cust.get_address()[:24]
        print(
            f"{cust.get_customer_id():<8} {name:<20} {email:<26} "
            f"{cust.get_mobile():<12} {addr:<26}"
        )
    print("-" * 96)


def display_orders_table(orders):
    """Print a summary table of Order objects."""
    if not orders:
        print("\nNo orders found.")
        return
    print("\n" + "-" * 82)
    print(
        f"{'Order ID':<10} {'Cust ID':<10} {'Items':>6} "
        f"{'Total (INR)':>14} {'Status':<12} {'Order Date':<20}"
    )
    print("-" * 82)
    for order in orders:
        print(
            f"{order.get_order_id():<10} {order.get_customer_id():<10} "
            f"{len(order.get_products()):>6} {order.get_total_amount():>14.2f} "
            f"{order.get_status():<12} {order.get_order_date():<20}"
        )
    print("-" * 82)


def display_order_details(details):
    """Print itemized breakdown for a single order."""
    print("\n" + "=" * 74)
    print(f"Order ID   : {details['order_id']}")
    print(f"Customer   : {details['customer_name']} ({details['customer_id']})")
    print(f"Order Date : {details['order_date']}")
    print(f"Status     : {details['status']}")
    print("-" * 74)
    items = details["items"]
    if not items:
        print("No products added to this order yet.")
    else:
        print(
            f"{'Prod ID':<10} {'Product Name':<28} {'Qty':>6} "
            f"{'Unit Price':>12} {'Subtotal':>12}"
        )
        print("-" * 74)
        for item in items:
            print(
                f"{item['product_id']:<10} {item['product_name'][:26]:<28} "
                f"{item['quantity']:>6} {item['unit_price']:>12.2f} "
                f"{item['subtotal']:>12.2f}"
            )
    print("-" * 74)
    print(f"{'TOTAL AMOUNT (INR):':>60} {details['total_amount']:>12.2f}")
    print("=" * 74)


def handle_product_menu(product_manager, order_manager):
    """Submenu for Product Management operations."""
    while True:
        print("\n--- Product Management ---")
        print("1. Add Product")
        print("2. View All Products")
        print("3. Search Product (ID / Name / Category)")
        print("4. Update Product")
        print("5. Remove Product")
        print("6. View Stock Levels")
        print("0. Back to Main Menu")

        choice = input("Enter choice: ").strip().lstrip("\ufeff")
        try:
            if choice == "1":
                pid = input("Product ID (e.g., P106): ")
                name = input("Product Name: ")
                category = input("Category: ")
                price = input("Price (INR): ")
                stock = input("Stock Quantity: ")
                product = product_manager.add_product(pid, name, category, price, stock)
                print(f"\n[SUCCESS] Added product: {product}")

            elif choice == "2":
                display_products_table(product_manager.get_all_products())

            elif choice == "3":
                keyword = input("Enter search keyword (ID, name, or category): ")
                results = product_manager.search_products(keyword)
                display_products_table(results)

            elif choice == "4":
                pid = input("Enter Product ID to update: ")
                existing = product_manager.get_product(pid)
                print(f"Current: {existing}")
                new_name = prompt_optional("New Name", existing.get_product_name())
                new_cat = prompt_optional("New Category", existing.get_category())
                new_price = prompt_optional("New Price", f"{existing.get_price():.2f}")
                new_stock = prompt_optional("New Stock", existing.get_stock_quantity())
                updated = product_manager.update_product(
                    pid,
                    product_name=new_name,
                    category=new_cat,
                    price=new_price,
                    stock_quantity=new_stock,
                )
                print(f"\n[SUCCESS] Updated product: {updated}")

            elif choice == "5":
                pid = input("Enter Product ID to remove: ")
                removed = product_manager.remove_product(
                    pid, orders=order_manager.get_all_orders()
                )
                print(f"\n[SUCCESS] Removed product: {removed.get_product_id()}")

            elif choice == "6":
                stock_rows = product_manager.get_stock_summary()
                if not stock_rows:
                    print("\nNo products in catalog.")
                else:
                    print("\n" + "-" * 64)
                    print(f"{'ID':<8} {'Product Name':<28} {'Category':<14} {'Stock':>8}")
                    print("-" * 64)
                    for row in stock_rows:
                        print(
                            f"{row['product_id']:<8} {row['product_name'][:26]:<28} "
                            f"{row['category'][:12]:<14} {row['stock_quantity']:>8}"
                        )
                    print("-" * 64)

            elif choice == "0":
                break
            else:
                print("\n[ERROR] Invalid menu choice. Please select 0-6.")
        except EcommerceError as exc:
            print(f"\n[ERROR] {exc}")
        except Exception as exc:
            print(f"\n[ERROR] Unexpected error: {exc}")


def handle_customer_menu(customer_manager):
    """Submenu for Customer Management operations."""
    while True:
        print("\n--- Customer Management ---")
        print("1. Register Customer")
        print("2. View All Customers")
        print("3. Search Customer (ID / Name / Email / Mobile)")
        print("4. Update Customer Details")
        print("0. Back to Main Menu")

        choice = input("Enter choice: ").strip().lstrip("\ufeff")
        try:
            if choice == "1":
                cid = input("Customer ID (e.g., C104): ")
                name = input("Full Name: ")
                email = input("Email Address: ")
                mobile = input("10-Digit Mobile Number (starts with 6-9): ")
                address = input("Delivery Address: ")
                customer = customer_manager.register_customer(
                    cid, name, email, mobile, address
                )
                print(f"\n[SUCCESS] Registered customer: {customer}")

            elif choice == "2":
                display_customers_table(customer_manager.get_all_customers())

            elif choice == "3":
                keyword = input("Enter search keyword (ID, name, email, or mobile): ")
                results = customer_manager.search_customers(keyword)
                display_customers_table(results)

            elif choice == "4":
                cid = input("Enter Customer ID to update: ")
                existing = customer_manager.get_customer(cid)
                print(f"Current: {existing}")
                new_name = prompt_optional("New Name", existing.get_name())
                new_email = prompt_optional("New Email", existing.get_email())
                new_mobile = prompt_optional("New Mobile", existing.get_mobile())
                new_address = prompt_optional("New Address", existing.get_address())
                updated = customer_manager.update_customer(
                    cid,
                    name=new_name,
                    email=new_email,
                    mobile=new_mobile,
                    address=new_address,
                )
                print(f"\n[SUCCESS] Updated customer: {updated}")

            elif choice == "0":
                break
            else:
                print("\n[ERROR] Invalid menu choice. Please select 0-4.")
        except EcommerceError as exc:
            print(f"\n[ERROR] {exc}")
        except Exception as exc:
            print(f"\n[ERROR] Unexpected error: {exc}")


def handle_order_menu(order_manager):
    """Submenu for Order Management operations."""
    while True:
        print("\n--- Order Management ---")
        print("1. Create New Order (Pending)")
        print("2. Add Product to Pending Order")
        print("3. Change Product Quantity in Pending Order")
        print("4. Remove Product from Pending Order")
        print("5. View Order Details")
        print("6. Confirm Order")
        print("7. Cancel Order")
        print("8. View All Orders")
        print("0. Back to Main Menu")

        choice = input("Enter choice: ").strip().lstrip("\ufeff")
        try:
            if choice == "1":
                oid = input("Order ID (e.g., O104): ")
                cid = input("Existing Customer ID (e.g., C101): ")
                order = order_manager.create_order(oid, cid)
                print(f"\n[SUCCESS] Created order: {order}")

            elif choice == "2":
                oid = input("Pending Order ID: ")
                pid = input("Product ID to add: ")
                qty = input("Quantity: ")
                order = order_manager.add_product_to_order(oid, pid, qty)
                print(
                    f"\n[SUCCESS] Product added. Updated Total: INR {order.get_total_amount():.2f}"
                )

            elif choice == "3":
                oid = input("Pending Order ID: ")
                pid = input("Product ID to update: ")
                new_qty = input("New Quantity: ")
                order = order_manager.change_product_quantity(oid, pid, new_qty)
                print(
                    f"\n[SUCCESS] Quantity updated. Updated Total: INR {order.get_total_amount():.2f}"
                )

            elif choice == "4":
                oid = input("Pending Order ID: ")
                pid = input("Product ID to remove: ")
                order = order_manager.remove_product_from_order(oid, pid)
                print(
                    f"\n[SUCCESS] Product removed. Updated Total: INR {order.get_total_amount():.2f}"
                )

            elif choice == "5":
                oid = input("Order ID to view: ")
                details = order_manager.get_order_details(oid)
                display_order_details(details)

            elif choice == "6":
                oid = input("Order ID to confirm: ")
                order = order_manager.confirm_order(oid)
                print(
                    f"\n[SUCCESS] Order '{order.get_order_id()}' Confirmed! "
                    f"Stock deducted. Total: INR {order.get_total_amount():.2f}"
                )

            elif choice == "7":
                oid = input("Order ID to cancel: ")
                order = order_manager.cancel_order(oid)
                print(
                    f"\n[SUCCESS] Order '{order.get_order_id()}' is now Cancelled."
                )

            elif choice == "8":
                display_orders_table(order_manager.get_all_orders())

            elif choice == "0":
                break
            else:
                print("\n[ERROR] Invalid menu choice. Please select 0-8.")
        except EcommerceError as exc:
            print(f"\n[ERROR] {exc}")
        except Exception as exc:
            print(f"\n[ERROR] Unexpected error: {exc}")


def handle_reports_menu(report_manager):
    """Submenu for analytical and operational reports."""
    while True:
        print("\n--- Reports & Analytics ---")
        print("1. Product Inventory Report")
        print("2. Low-Stock Products Report")
        print("3. Customer Order History")
        print("4. Total Orders Count")
        print("5. Total Sales (Confirmed Orders Only)")
        print("6. Order Status Summary")
        print("0. Back to Main Menu")

        choice = input("Enter choice: ").strip().lstrip("\ufeff")
        try:
            if choice == "1":
                report = report_manager.get_inventory_report()
                items = report["items"]
                if not items:
                    print("\nInventory is empty.")
                else:
                    print("\n" + "-" * 94)
                    print(
                        f"{'ID':<8} {'Product Name':<26} {'Category':<14} "
                        f"{'Price':>10} {'Stock':>7} {'Value':>12} {'Status':<12}"
                    )
                    print("-" * 94)
                    for item in items:
                        print(
                            f"{item['product_id']:<8} {item['product_name'][:24]:<26} "
                            f"{item['category'][:12]:<14} {item['price']:>10.2f} "
                            f"{item['stock_quantity']:>7} {item['stock_value']:>12.2f} "
                            f"{item['stock_status']:<12}"
                        )
                    print("-" * 94)
                    print(
                        f"Total Products: {report['total_products']} | "
                        f"Total Units: {report['total_units']} | "
                        f"Total Inventory Value: INR {report['total_value']:.2f}"
                    )

            elif choice == "2":
                raw_threshold = input("Enter stock threshold (default 5): ").strip()
                threshold = 5 if not raw_threshold else raw_threshold
                low_items = report_manager.get_low_stock_products(threshold)
                if not low_items:
                    print(f"\nNo products found with stock <= {threshold}.")
                else:
                    print(f"\nLow-Stock Products (Stock <= {threshold}):")
                    print("-" * 74)
                    print(
                        f"{'ID':<8} {'Product Name':<28} {'Category':<16} "
                        f"{'Price':>10} {'Stock':>8}"
                    )
                    print("-" * 74)
                    for item in low_items:
                        print(
                            f"{item['product_id']:<8} {item['product_name'][:26]:<28} "
                            f"{item['category'][:14]:<16} {item['price']:>10.2f} "
                            f"{item['stock_quantity']:>8}"
                        )
                    print("-" * 74)

            elif choice == "3":
                cid = input("Enter Customer ID: ")
                history = report_manager.get_customer_order_history(cid)
                cust = history["customer"]
                orders = history["orders"]
                print(
                    f"\nOrder History for {cust['name']} ({cust['customer_id']}) | "
                    f"Email: {cust['email']}"
                )
                if not orders:
                    print("No orders placed by this customer yet.")
                else:
                    print("-" * 78)
                    print(
                        f"{'Order ID':<10} {'Items':>6} {'Total (INR)':>14} "
                        f"{'Status':<12} {'Order Date':<20}"
                    )
                    print("-" * 78)
                    for row in orders:
                        print(
                            f"{row['order_id']:<10} {row['total_items']:>6} "
                            f"{row['total_amount']:>14.2f} {row['status']:<12} "
                            f"{row['order_date']:<20}"
                        )
                    print("-" * 78)

            elif choice == "4":
                total = report_manager.get_total_orders_count()
                print(f"\nTotal Orders Count: {total}")

            elif choice == "5":
                sales = report_manager.get_total_sales()
                print(f"\nTotal Confirmed Sales: INR {sales:.2f}")

            elif choice == "6":
                summary = report_manager.get_order_status_summary()
                print("\nOrder Status Summary:")
                print("-" * 34)
                print(f"{'Status':<16} {'Order Count':>14}")
                print("-" * 34)
                for status_name in ("Pending", "Confirmed", "Cancelled"):
                    print(f"{status_name:<16} {summary.get(status_name, 0):>14}")
                print("-" * 34)

            elif choice == "0":
                break
            else:
                print("\n[ERROR] Invalid menu choice. Please select 0-6.")
        except EcommerceError as exc:
            print(f"\n[ERROR] {exc}")
        except Exception as exc:
            print(f"\n[ERROR] Unexpected error: {exc}")


def initialize_system(data_dir=None, config_path=None):
    """Initialize storage handlers, seed MySQL if empty, and build managers."""
    file_handler = FileHandler(data_dir=data_dir)
    db_handler = DBHandler(config_path=config_path)

    if db_handler.is_connected():
        try:
            seeded = db_handler.sync_seed_to_mysql(
                file_handler.load_products(),
                file_handler.load_customers(),
                file_handler.load_orders(),
            )
            if seeded:
                print("[INFO] Seeded empty MySQL database from data/*.json files.")
        except EcommerceError as exc:
            print(f"[WARNING] Initial MySQL seed skipped: {exc}")

    product_manager = ProductManager(file_handler, db_handler)
    customer_manager = CustomerManager(file_handler, db_handler)
    order_manager = OrderManager(
        file_handler, product_manager, customer_manager, db_handler
    )
    report_manager = ReportManager(
        product_manager, customer_manager, order_manager, db_handler
    )

    if db_handler.is_connected():
        product_manager.sync_to_json()
        customer_manager.sync_to_json()
        order_manager.sync_to_json()

    return (
        file_handler,
        db_handler,
        product_manager,
        customer_manager,
        order_manager,
        report_manager,
    )


def main():
    """Run the main interactive console loop."""
    try:
        (
            _file_handler,
            db_handler,
            product_manager,
            customer_manager,
            order_manager,
            report_manager,
        ) = initialize_system()
    except Exception as exc:
        print(f"[FATAL] Failed to initialize application: {exc}")
        return

    print_banner(db_handler)

    while True:
        print("\n=== MAIN MENU ===")
        print("1. Product Management")
        print("2. Customer Management")
        print("3. Order Management")
        print("4. Reports")
        print("5. Storage & MySQL Connection Status")
        print("0. Exit")

        try:
            choice = input("Select an option (0-5): ").strip().lstrip("\ufeff")
            if choice == "1":
                handle_product_menu(product_manager, order_manager)
            elif choice == "2":
                handle_customer_menu(customer_manager)
            elif choice == "3":
                handle_order_menu(order_manager)
            elif choice == "4":
                handle_reports_menu(report_manager)
            elif choice == "5":
                print_banner(db_handler)
            elif choice.lower() in ("0", "0.exit", "exit"):
                print("\nThank you for using the E-Commerce Product & Order Management System.")
                sys.exit(0)
            else:
                print("\n[ERROR] Invalid selection. Please enter 0-5.")
        except (KeyboardInterrupt, EOFError):
            print("\n\nExiting application safely. Goodbye!")
            break
        except Exception as exc:
            print(f"\n[ERROR] Unexpected error: {exc}")


if __name__ == "__main__":
    main()
