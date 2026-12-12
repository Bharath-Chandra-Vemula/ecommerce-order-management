"""Automated verification suite using core Python assert statements."""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from modules.customer_manager import CustomerManager
from modules.exceptions import (
    DuplicateRecordError,
    EmptyOrderError,
    InsufficientStockError,
    InvalidInputError,
    OrderStateError,
    RecordNotFoundError,
)
from modules.file_handler import FileHandler
from modules.models import BaseEntity, Customer, Order, Person, Product
from modules.order_manager import OrderManager
from modules.product_manager import ProductManager
from modules.report_manager import ReportManager
from modules.validators import (
    validate_email,
    validate_id,
    validate_mobile,
    validate_non_negative_float,
    validate_positive_int,
)


def assert_raises(exc_type, func, *args, **kwargs):
    """Verify that calling func(*args, **kwargs) raises exc_type."""
    try:
        func(*args, **kwargs)
    except exc_type:
        return
    raise AssertionError(f"Expected {exc_type.__name__} to be raised by {func.__name__}.")


def cleanup_test_dir(test_dir):
    """Remove temporary JSON files and directory created during tests."""
    if not os.path.exists(test_dir):
        return
    for name in os.listdir(test_dir):
        file_path = os.path.join(test_dir, name)
        if os.path.isfile(file_path):
            os.remove(file_path)
    os.rmdir(test_dir)


def test_validators():
    """Verify regex and numeric validators."""
    assert validate_email("User.Name+1@Example.COM") == "user.name+1@example.com"
    assert_raises(InvalidInputError, validate_email, "bad-email@")
    assert validate_mobile("9876543210") == "9876543210"
    assert_raises(InvalidInputError, validate_mobile, "5876543210")
    assert_raises(InvalidInputError, validate_mobile, "98765")
    assert validate_id("p101", "Product ID") == "P101"
    assert_raises(InvalidInputError, validate_id, "101P", "Product ID")
    assert validate_non_negative_float("199.5", "Price") == 199.5
    assert_raises(InvalidInputError, validate_non_negative_float, -1, "Price")
    assert validate_positive_int("3", "Quantity") == 3
    assert_raises(InvalidInputError, validate_positive_int, 0, "Quantity")


def test_oop_models():
    """Verify encapsulation, inheritance, polymorphism, and serialization."""
    prod = Product("P101", "Mouse", "Electronics", 500.0, 10)
    assert isinstance(prod, BaseEntity)
    assert prod.get_price() == 500.0
    assert prod.get_stock_quantity() == 10
    assert hasattr(prod, "_Product__price")
    assert_raises(InvalidInputError, prod.set_price, -10)
    assert_raises(InvalidInputError, prod.set_stock_quantity, -1)
    assert "Mouse" in str(prod)

    cust = Customer("C101", "Aarav", "aarav@example.com", "9876543210", "Bengaluru")
    assert isinstance(cust, Person)
    assert isinstance(cust, BaseEntity)
    assert "Aarav" in str(cust)

    reloaded_prod = Product.from_dict(prod.to_dict())
    assert reloaded_prod.get_product_id() == "P101"
    reloaded_cust = Customer.from_dict(cust.to_dict())
    assert reloaded_cust.get_email() == "aarav@example.com"


def test_managers_and_business_rules(test_dir):
    """Verify product, customer, order, stock rules, and reporting."""
    fh = FileHandler(data_dir=test_dir)
    pm = ProductManager(fh, db_handler=None)
    cm = CustomerManager(fh, db_handler=None)
    om = OrderManager(fh, pm, cm, db_handler=None)
    rm = ReportManager(pm, cm, om, db_handler=None)

    # 1. Product rules
    pm.add_product("P101", "Wireless Mouse", "Electronics", 800.0, 10)
    pm.add_product("P102", "USB Cable", "Accessories", 250.0, 4)
    assert_raises(
        DuplicateRecordError,
        pm.add_product,
        "P101",
        "Duplicate Mouse",
        "Electronics",
        900.0,
        5,
    )
    assert_raises(
        InvalidInputError,
        pm.add_product,
        "P103",
        "Bad Price",
        "Electronics",
        -50.0,
        5,
    )
    assert_raises(
        InvalidInputError,
        pm.add_product,
        "P103",
        "Bad Stock",
        "Electronics",
        50.0,
        -2,
    )
    assert len(pm.search_products("mouse")) == 1
    assert len(pm.search_products("ACCESSORIES")) == 1
    pm.update_product("P102", price=300.0)
    assert pm.get_product("P102").get_price() == 300.0

    # 2. Customer rules
    cm.register_customer("C101", "Aarav", "aarav@example.com", "9876543210", "Bengaluru")
    assert_raises(
        DuplicateRecordError,
        cm.register_customer,
        "C101",
        "Dup ID",
        "other@example.com",
        "9876543211",
        "Pune",
    )
    assert_raises(
        DuplicateRecordError,
        cm.register_customer,
        "C102",
        "Dup Email",
        "aarav@example.com",
        "9876543211",
        "Pune",
    )
    cm.register_customer("C102", "Priya", "priya@example.com", "9123456789", "Hyderabad")
    assert len(cm.search_customers("9123456789")) == 1
    cm.update_customer("C102", address="Jubilee Hills, Hyderabad")
    assert cm.get_customer("C102").get_address() == "Jubilee Hills, Hyderabad"

    # 3. Order creation & validation rules
    assert_raises(RecordNotFoundError, om.create_order, "O101", "C999")
    om.create_order("O101", "C101")
    assert_raises(EmptyOrderError, om.confirm_order, "O101")

    assert_raises(InsufficientStockError, om.add_product_to_order, "O101", "P101", 11)
    assert_raises(InvalidInputError, om.add_product_to_order, "O101", "P101", 0)

    om.add_product_to_order("O101", "P101", 3)
    om.add_product_to_order("O101", "P102", 2)
    assert om.get_order("O101").get_total_amount() == 3000.0

    om.change_product_quantity("O101", "P101", 2)
    assert om.get_order("O101").get_total_amount() == 2200.0

    om.remove_product_from_order("O101", "P102")
    assert om.get_order("O101").get_total_amount() == 1600.0

    # Product referenced in order cannot be removed
    assert_raises(
        OrderStateError,
        pm.remove_product,
        "P101",
        orders=om.get_all_orders(),
    )

    # 4. Confirm order -> deducts stock; cannot confirm again or modify
    om.confirm_order("O101")
    assert om.get_order("O101").get_status() == "Confirmed"
    assert pm.get_product("P101").get_stock_quantity() == 8
    assert_raises(OrderStateError, om.confirm_order, "O101")
    assert_raises(OrderStateError, om.add_product_to_order, "O101", "P102", 1)

    # 5. Pending order cancellation -> does NOT change stock
    om.create_order("O102", "C102")
    om.add_product_to_order("O102", "P102", 1)
    om.cancel_order("O102")
    assert om.get_order("O102").get_status() == "Cancelled"
    assert pm.get_product("P102").get_stock_quantity() == 4
    assert_raises(OrderStateError, om.cancel_order, "O102")

    # 6. Confirmed order cancellation -> RESTORES stock
    om.create_order("O103", "C102")
    om.add_product_to_order("O103", "P101", 5)
    om.confirm_order("O103")
    assert pm.get_product("P101").get_stock_quantity() == 3
    om.cancel_order("O103")
    assert om.get_order("O103").get_status() == "Cancelled"
    assert pm.get_product("P101").get_stock_quantity() == 8

    # 7. Create one more Pending order to verify all 3 statuses in reports
    om.create_order("O104", "C101")
    om.add_product_to_order("O104", "P102", 2)

    # 8. Reports verification
    inv = rm.get_inventory_report()
    assert inv["total_products"] == 2
    assert inv["total_units"] == 12
    assert inv["total_value"] == 7600.0  # (8 * 800) + (4 * 300)

    low_stock = rm.get_low_stock_products(5)
    assert len(low_stock) == 1
    assert low_stock[0]["product_id"] == "P102"

    c101_hist = rm.get_customer_order_history("C101")
    assert len(c101_hist["orders"]) == 2

    assert rm.get_total_orders_count() == 4
    assert rm.get_total_sales() == 1600.0  # Only Confirmed order O101
    summary = rm.get_order_status_summary()
    assert summary == {"Pending": 1, "Confirmed": 1, "Cancelled": 2}

    # 9. Reload persistence check from JSON
    pm_reloaded = ProductManager(fh, db_handler=None)
    cm_reloaded = CustomerManager(fh, db_handler=None)
    om_reloaded = OrderManager(fh, pm_reloaded, cm_reloaded, db_handler=None)
    assert pm_reloaded.get_product("P101").get_stock_quantity() == 8
    assert om_reloaded.get_order("O101").get_status() == "Confirmed"
    assert om_reloaded.get_order("O103").get_status() == "Cancelled"


def run_all_tests():
    """Execute all test suites and report results."""
    test_dir = os.path.join(PROJECT_ROOT, "tests", "_temp_test_data")
    cleanup_test_dir(test_dir)
    os.makedirs(test_dir, exist_ok=True)
    try:
        test_validators()
        print("[PASS] test_validators")
        test_oop_models()
        print("[PASS] test_oop_models")
        test_managers_and_business_rules(test_dir)
        print("[PASS] test_managers_and_business_rules")
        print("\nAll automated tests passed successfully!")
    finally:
        cleanup_test_dir(test_dir)


if __name__ == "__main__":
    run_all_tests()
