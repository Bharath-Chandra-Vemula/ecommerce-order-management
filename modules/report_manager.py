"""Reporting and analytics module with MySQL SQL queries and Python fallback."""

from collections import Counter
from functools import reduce
from modules.validators import validate_non_negative_int


def iter_low_stock_products(products, threshold):
    """Generator yielding products whose stock quantity is at or below threshold."""
    for product in products:
        if product.get_stock_quantity() <= threshold:
            yield product


class ReportManager:
    """Generates inventory, stock alert, customer history, sales, and status reports."""

    def __init__(self, product_manager, customer_manager, order_manager, db_handler=None):
        self.__product_manager = product_manager
        self.__customer_manager = customer_manager
        self.__order_manager = order_manager
        self.__db_handler = db_handler

    def get_inventory_report(self):
        """Return product inventory rows, unit count, and total inventory valuation."""
        if self.__db_handler is not None and self.__db_handler.is_connected():
            sql_report = self.__db_handler.get_inventory_report_sql()
            if sql_report is not None:
                return sql_report

        products = self.__product_manager.get_all_products()
        items = []
        for prod in products:
            stock_val = round(prod.get_price() * prod.get_stock_quantity(), 2)
            if prod.get_stock_quantity() == 0:
                stock_status = "Out of Stock"
            elif prod.get_stock_quantity() <= 5:
                stock_status = "Low Stock"
            else:
                stock_status = "In Stock"
            items.append(
                {
                    "product_id": prod.get_product_id(),
                    "product_name": prod.get_product_name(),
                    "category": prod.get_category(),
                    "price": prod.get_price(),
                    "stock_quantity": prod.get_stock_quantity(),
                    "stock_value": stock_val,
                    "stock_status": stock_status,
                }
            )

        total_units = reduce(lambda acc, item: acc + item["stock_quantity"], items, 0)
        total_value = round(
            reduce(lambda acc, item: acc + item["stock_value"], items, 0.0), 2
        )
        return {
            "items": items,
            "total_products": len(items),
            "total_units": total_units,
            "total_value": total_value,
        }

    def get_low_stock_products(self, threshold=5):
        """Return products whose stock_quantity is less than or equal to threshold."""
        clean_threshold = validate_non_negative_int(threshold, "Low-stock threshold")

        if self.__db_handler is not None and self.__db_handler.is_connected():
            sql_rows = self.__db_handler.get_low_stock_report_sql(clean_threshold)
            if sql_rows is not None:
                return sql_rows

        products = self.__product_manager.get_all_products()
        low_stock_gen = iter_low_stock_products(products, clean_threshold)
        filtered = sorted(
            list(low_stock_gen),
            key=lambda p: (p.get_stock_quantity(), p.get_product_id()),
        )
        return [prod.to_dict() for prod in filtered]

    def get_customer_order_history(self, customer_id):
        """Return customer details and all orders placed by that customer."""
        customer = self.__customer_manager.get_customer(customer_id)
        clean_cid = customer.get_customer_id()

        if self.__db_handler is not None and self.__db_handler.is_connected():
            sql_history = self.__db_handler.get_customer_order_history_sql(clean_cid)
            if sql_history is not None:
                return {
                    "customer": customer.to_dict(),
                    "orders": sql_history,
                }

        all_orders = self.__order_manager.get_all_orders()
        customer_orders = list(
            filter(lambda o: o.get_customer_id() == clean_cid, all_orders)
        )
        customer_orders = sorted(
            customer_orders,
            key=lambda o: (o.get_order_date(), o.get_order_id()),
            reverse=True,
        )

        rows = []
        for order in customer_orders:
            total_items = sum(order.get_quantities().values())
            rows.append(
                {
                    "order_id": order.get_order_id(),
                    "customer_id": clean_cid,
                    "customer_label": f"{customer.get_name()} ({clean_cid})",
                    "total_amount": order.get_total_amount(),
                    "order_date": order.get_order_date(),
                    "status": order.get_status(),
                    "total_items": total_items,
                }
            )
        return {
            "customer": customer.to_dict(),
            "orders": rows,
        }

    def get_total_orders_count(self):
        """Return total number of orders across all statuses."""
        if self.__db_handler is not None and self.__db_handler.is_connected():
            totals = self.__db_handler.get_sales_totals_sql()
            if totals is not None:
                return totals["total_orders"]
        return len(self.__order_manager.get_all_orders())

    def get_total_sales(self):
        """Return total sales amount for Confirmed orders only."""
        if self.__db_handler is not None and self.__db_handler.is_connected():
            totals = self.__db_handler.get_sales_totals_sql()
            if totals is not None:
                return totals["total_sales"]

        confirmed_orders = list(
            filter(
                lambda o: o.get_status() == "Confirmed",
                self.__order_manager.get_all_orders(),
            )
        )
        return round(
            reduce(lambda acc, o: acc + o.get_total_amount(), confirmed_orders, 0.0),
            2,
        )

    def get_order_status_summary(self):
        """Return counts of Pending, Confirmed, and Cancelled orders."""
        if self.__db_handler is not None and self.__db_handler.is_connected():
            sql_summary = self.__db_handler.get_order_status_summary_sql()
            if sql_summary is not None:
                return sql_summary

        counts = Counter(
            [order.get_status() for order in self.__order_manager.get_all_orders()]
        )
        return {
            "Pending": counts.get("Pending", 0),
            "Confirmed": counts.get("Confirmed", 0),
            "Cancelled": counts.get("Cancelled", 0),
        }
