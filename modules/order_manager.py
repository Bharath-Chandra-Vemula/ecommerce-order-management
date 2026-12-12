"""Order lifecycle management, stock validation, confirmation, and cancellation."""

from modules.exceptions import (
    DuplicateRecordError,
    EmptyOrderError,
    InsufficientStockError,
    OrderStateError,
    RecordNotFoundError,
)
from modules.models import Order
from modules.validators import validate_id, validate_positive_int


class OrderManager:
    """Manages orders, line items, stock deductions, and stock restorations."""

    def __init__(self, file_handler, product_manager, customer_manager, db_handler=None):
        self.__file_handler = file_handler
        self.__product_manager = product_manager
        self.__customer_manager = customer_manager
        self.__db_handler = db_handler
        self.__orders = {}
        self.load_orders()

    def load_orders(self):
        """Load orders from MySQL if connected, otherwise from JSON storage."""
        self.__orders = {}
        if self.__db_handler is not None and self.__db_handler.is_connected():
            rows = self.__db_handler.fetch_all_orders()
        else:
            rows = self.__file_handler.load_orders()

        for row in rows:
            order = Order.from_dict(row)
            self.__orders[order.get_order_id()] = order

    def sync_to_json(self):
        """Write all orders to data/orders.json."""
        records = [
            order.to_dict()
            for order in sorted(self.__orders.values(), key=lambda o: o.get_order_id())
        ]
        self.__file_handler.save_orders(records)

    def get_order(self, order_id):
        """Retrieve an order by ID or raise RecordNotFoundError."""
        clean_id = validate_id(order_id, "Order ID")
        if clean_id not in self.__orders:
            raise RecordNotFoundError(f"Order '{clean_id}' was not found.")
        return self.__orders[clean_id]

    def get_all_orders(self):
        """Return all orders sorted by order_id."""
        return sorted(self.__orders.values(), key=lambda o: o.get_order_id())

    def __ensure_pending(self, order, action_label):
        """Ensure an order is in Pending status before modification."""
        if order.get_status() != "Pending":
            raise OrderStateError(
                f"Cannot {action_label} order '{order.get_order_id()}' because its "
                f"status is '{order.get_status()}' (must be 'Pending')."
            )

    def create_order(self, order_id, customer_id):
        """Create a new Pending order for an existing customer."""
        clean_order_id = validate_id(order_id, "Order ID")
        if clean_order_id in self.__orders:
            raise DuplicateRecordError(
                f"Order with ID '{clean_order_id}' already exists."
            )

        customer = self.__customer_manager.get_customer(customer_id)
        order = Order(
            order_id=clean_order_id,
            customer_id=customer.get_customer_id(),
            products=[],
            quantities={},
            total_amount=0.0,
            status="Pending",
        )

        if self.__db_handler is not None and self.__db_handler.is_connected():
            self.__db_handler.save_order(order.to_dict())

        self.__orders[clean_order_id] = order
        self.sync_to_json()
        return order

    def add_product_to_order(self, order_id, product_id, quantity):
        """Add a product to a Pending order while enforcing available stock limits."""
        order = self.get_order(order_id)
        self.__ensure_pending(order, "add products to")

        product = self.__product_manager.get_product(product_id)
        qty = validate_positive_int(quantity, "Order quantity")

        existing_qty = order.get_product_quantity(product.get_product_id())
        total_requested = existing_qty + qty
        available = product.get_stock_quantity()

        if total_requested > available:
            raise InsufficientStockError(
                f"Insufficient stock for '{product.get_product_name()}' "
                f"({product.get_product_id()}). Available: {available}, "
                f"Already in order: {existing_qty}, Requested add: {qty}."
            )

        order.add_item(
            product_id=product.get_product_id(),
            product_name=product.get_product_name(),
            unit_price=product.get_price(),
            quantity=qty,
        )

        if self.__db_handler is not None and self.__db_handler.is_connected():
            self.__db_handler.save_order(order.to_dict())
        self.sync_to_json()
        return order

    def change_product_quantity(self, order_id, product_id, new_quantity):
        """Update a product's quantity in a Pending order with stock validation."""
        order = self.get_order(order_id)
        self.__ensure_pending(order, "modify quantities in")

        clean_pid = validate_id(product_id, "Product ID")
        if not order.has_product(clean_pid):
            raise RecordNotFoundError(
                f"Product '{clean_pid}' is not present in order '{order.get_order_id()}'."
            )

        product = self.__product_manager.get_product(clean_pid)
        qty = validate_positive_int(new_quantity, "New quantity")
        available = product.get_stock_quantity()

        if qty > available:
            raise InsufficientStockError(
                f"Insufficient stock for '{product.get_product_name()}' ({clean_pid}). "
                f"Available: {available}, Requested: {qty}."
            )

        order.set_item_quantity(clean_pid, qty)
        if self.__db_handler is not None and self.__db_handler.is_connected():
            self.__db_handler.save_order(order.to_dict())
        self.sync_to_json()
        return order

    def remove_product_from_order(self, order_id, product_id):
        """Remove a product from a Pending order and recalculate the total."""
        order = self.get_order(order_id)
        self.__ensure_pending(order, "remove products from")

        clean_pid = validate_id(product_id, "Product ID")
        if not order.has_product(clean_pid):
            raise RecordNotFoundError(
                f"Product '{clean_pid}' is not present in order '{order.get_order_id()}'."
            )

        order.remove_item(clean_pid)
        if self.__db_handler is not None and self.__db_handler.is_connected():
            self.__db_handler.save_order(order.to_dict())
        self.sync_to_json()
        return order

    def get_order_details(self, order_id):
        """Return complete order breakdown including customer info and line items."""
        order = self.get_order(order_id)
        customer_name = "Unknown"
        try:
            customer = self.__customer_manager.get_customer(order.get_customer_id())
            customer_name = customer.get_name()
        except RecordNotFoundError:
            pass

        return {
            "order": order,
            "order_id": order.get_order_id(),
            "customer_id": order.get_customer_id(),
            "customer_name": customer_name,
            "order_date": order.get_order_date(),
            "status": order.get_status(),
            "total_amount": order.get_total_amount(),
            "items": order.get_line_items(),
        }

    def confirm_order(self, order_id):
        """Confirm a Pending non-empty order after verifying and deducting stock."""
        order = self.get_order(order_id)
        current_status = order.get_status()
        if current_status != "Pending":
            raise OrderStateError(
                f"Order '{order.get_order_id()}' is already '{current_status}' and cannot be confirmed."
            )

        if order.is_empty():
            raise EmptyOrderError(
                f"Order '{order.get_order_id()}' has no products and cannot be confirmed."
            )

        quantities = order.get_quantities()
        verified_products = []

        # Re-verify stock availability for every item before mutating any product stock.
        for pid, qty in quantities.items():
            product = self.__product_manager.get_product(pid)
            if qty > product.get_stock_quantity():
                raise InsufficientStockError(
                    f"Cannot confirm order '{order.get_order_id()}': insufficient stock for "
                    f"'{product.get_product_name()}' ({pid}). "
                    f"Available: {product.get_stock_quantity()}, Required: {qty}."
                )
            verified_products.append((product, qty))

        stock_updates = {}
        for product, qty in verified_products:
            product.adjust_stock(-qty)
            stock_updates[product.get_product_id()] = product.get_stock_quantity()

        order.set_status("Confirmed")

        try:
            if self.__db_handler is not None and self.__db_handler.is_connected():
                self.__db_handler.update_order_status_and_stock(
                    order.to_dict(), stock_updates
                )
            self.__product_manager.sync_to_json()
            self.sync_to_json()
        except Exception:
            for product, qty in verified_products:
                product.adjust_stock(qty)
            order.set_status("Pending")
            raise

        return order

    def cancel_order(self, order_id):
        """Cancel a Pending or Confirmed order; restore stock only if Confirmed."""
        order = self.get_order(order_id)
        current_status = order.get_status()

        if current_status == "Cancelled":
            raise OrderStateError(
                f"Order '{order.get_order_id()}' is already Cancelled."
            )

        restored_products = []
        stock_updates = {}

        if current_status == "Confirmed":
            for pid, qty in order.get_quantities().items():
                product = self.__product_manager.get_product(pid)
                product.adjust_stock(qty)
                restored_products.append((product, qty))
                stock_updates[pid] = product.get_stock_quantity()

        order.set_status("Cancelled")

        try:
            if self.__db_handler is not None and self.__db_handler.is_connected():
                self.__db_handler.update_order_status_and_stock(
                    order.to_dict(), stock_updates
                )
            if restored_products:
                self.__product_manager.sync_to_json()
            self.sync_to_json()
        except Exception:
            for product, qty in restored_products:
                product.adjust_stock(-qty)
            order.set_status(current_status)
            raise

        return order
