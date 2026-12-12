"""OOP entity models with encapsulation, inheritance, and polymorphism."""

from datetime import datetime
from functools import reduce
from modules.exceptions import InsufficientStockError, InvalidInputError
from modules.validators import (
    validate_email,
    validate_id,
    validate_mobile,
    validate_non_empty,
    validate_non_negative_float,
    validate_non_negative_int,
    validate_order_status,
    validate_positive_int,
)


class BaseEntity:
    """Base class for all domain entities providing common serialization interface."""

    def __init__(self, entity_id):
        self.__entity_id = validate_id(entity_id, "Entity ID")

    def get_entity_id(self):
        """Return the unique entity identifier."""
        return self.__entity_id

    def matches_keyword(self, keyword):
        """Return True if the entity matches a search keyword (polymorphic hook)."""
        if not keyword:
            return True
        return keyword.strip().lower() in self.__entity_id.lower()

    def to_dict(self):
        """Serialize entity attributes to a dictionary."""
        return {"entity_id": self.__entity_id}

    def __str__(self):
        return f"Entity(id={self.__entity_id})"


class Product(BaseEntity):
    """Represents a product in the e-commerce catalog."""

    def __init__(self, product_id, product_name, category, price, stock_quantity):
        validated_id = validate_id(product_id, "Product ID")
        super().__init__(validated_id)
        self.__product_id = validated_id
        self.__product_name = validate_non_empty(product_name, "Product name")
        self.__category = validate_non_empty(category, "Category")
        self.__price = validate_non_negative_float(price, "Price")
        self.__stock_quantity = validate_non_negative_int(stock_quantity, "Stock quantity")

    def get_product_id(self):
        """Return the product ID."""
        return self.__product_id

    def get_product_name(self):
        """Return the product name."""
        return self.__product_name

    def set_product_name(self, product_name):
        """Validate and update the product name."""
        self.__product_name = validate_non_empty(product_name, "Product name")

    def get_category(self):
        """Return the product category."""
        return self.__category

    def set_category(self, category):
        """Validate and update the product category."""
        self.__category = validate_non_empty(category, "Category")

    def get_price(self):
        """Return the product unit price."""
        return self.__price

    def set_price(self, price):
        """Validate and update the product unit price (must be >= 0)."""
        self.__price = validate_non_negative_float(price, "Price")

    def get_stock_quantity(self):
        """Return available stock quantity."""
        return self.__stock_quantity

    def set_stock_quantity(self, stock_quantity):
        """Validate and set stock quantity (must be >= 0)."""
        self.__stock_quantity = validate_non_negative_int(stock_quantity, "Stock quantity")

    def adjust_stock(self, delta):
        """Adjust stock by a positive or negative integer delta safely."""
        if not isinstance(delta, int) or isinstance(delta, bool):
            raise InvalidInputError("Stock adjustment must be an integer.")
        new_stock = self.__stock_quantity + delta
        if new_stock < 0:
            raise InsufficientStockError(
                f"Insufficient stock for '{self.__product_name}' ({self.__product_id}). "
                f"Available: {self.__stock_quantity}, Requested reduction: {abs(delta)}."
            )
        self.__stock_quantity = new_stock

    def update_details(self, product_name=None, category=None, price=None, stock_quantity=None):
        """Update one or more product fields using default arguments."""
        if product_name is not None:
            self.set_product_name(product_name)
        if category is not None:
            self.set_category(category)
        if price is not None:
            self.set_price(price)
        if stock_quantity is not None:
            self.set_stock_quantity(stock_quantity)

    def matches_keyword(self, keyword):
        """Case-insensitive match against product ID, name, or category."""
        if not keyword:
            return True
        term = keyword.strip().lower()
        return (
            term in self.__product_id.lower()
            or term in self.__product_name.lower()
            or term in self.__category.lower()
        )

    def to_dict(self):
        """Convert product to dictionary for JSON/DB persistence."""
        return {
            "product_id": self.__product_id,
            "product_name": self.__product_name,
            "category": self.__category,
            "price": round(float(self.__price), 2),
            "stock_quantity": int(self.__stock_quantity),
        }

    def from_dict(cls, data):
        """Construct a Product instance from a dictionary."""
        return cls(
            product_id=data["product_id"],
            product_name=data["product_name"],
            category=data["category"],
            price=data["price"],
            stock_quantity=data["stock_quantity"],
        )

    from_dict = classmethod(from_dict)

    def __str__(self):
        return (
            f"[{self.__product_id}] {self.__product_name} | "
            f"Category: {self.__category} | Price: {self.__price:.2f} | "
            f"Stock: {self.__stock_quantity}"
        )


class Person(BaseEntity):
    """Base person entity demonstrating multi-level inheritance with super()."""

    def __init__(self, entity_id, name, email, mobile, address):
        super().__init__(entity_id)
        self.__name = validate_non_empty(name, "Name")
        self.__email = validate_email(email)
        self.__mobile = validate_mobile(mobile)
        self.__address = validate_non_empty(address, "Address")

    def get_name(self):
        """Return person's full name."""
        return self.__name

    def set_name(self, name):
        """Validate and update person's full name."""
        self.__name = validate_non_empty(name, "Name")

    def get_email(self):
        """Return person's email address."""
        return self.__email

    def set_email(self, email):
        """Validate and update person's email address."""
        self.__email = validate_email(email)

    def get_mobile(self):
        """Return person's mobile number."""
        return self.__mobile

    def set_mobile(self, mobile):
        """Validate and update person's mobile number."""
        self.__mobile = validate_mobile(mobile)

    def get_address(self):
        """Return person's address."""
        return self.__address

    def set_address(self, address):
        """Validate and update person's address."""
        self.__address = validate_non_empty(address, "Address")

    def __str__(self):
        return f"{self.__name} ({self.__email}, {self.__mobile})"


class Customer(Person):
    """Represents a registered customer inheriting from Person."""

    def __init__(self, customer_id, name, email, mobile, address):
        validated_id = validate_id(customer_id, "Customer ID")
        super().__init__(validated_id, name, email, mobile, address)
        self.__customer_id = validated_id

    def get_customer_id(self):
        """Return the customer ID."""
        return self.__customer_id

    def update_details(self, name=None, email=None, mobile=None, address=None):
        """Update one or more customer fields using default arguments."""
        if name is not None:
            self.set_name(name)
        if email is not None:
            self.set_email(email)
        if mobile is not None:
            self.set_mobile(mobile)
        if address is not None:
            self.set_address(address)

    def matches_keyword(self, keyword):
        """Case-insensitive match against customer ID, name, email, or mobile."""
        if not keyword:
            return True
        term = keyword.strip().lower()
        return (
            term in self.__customer_id.lower()
            or term in self.get_name().lower()
            or term in self.get_email().lower()
            or term in self.get_mobile().lower()
        )

    def to_dict(self):
        """Convert customer to dictionary for JSON/DB persistence."""
        return {
            "customer_id": self.__customer_id,
            "name": self.get_name(),
            "email": self.get_email(),
            "mobile": self.get_mobile(),
            "address": self.get_address(),
        }

    def from_dict(cls, data):
        """Construct a Customer instance from a dictionary."""
        return cls(
            customer_id=data["customer_id"],
            name=data["name"],
            email=data["email"],
            mobile=data["mobile"],
            address=data["address"],
        )

    from_dict = classmethod(from_dict)

    def __str__(self):
        return (
            f"[{self.__customer_id}] {self.get_name()} | "
            f"Email: {self.get_email()} | Mobile: {self.get_mobile()} | "
            f"Address: {self.get_address()}"
        )


class Order(BaseEntity):
    """Represents a customer order containing products, quantities, and lifecycle state."""

    def __init__(
        self,
        order_id,
        customer_id,
        products=None,
        quantities=None,
        total_amount=0.0,
        order_date=None,
        status="Pending",
    ):
        validated_id = validate_id(order_id, "Order ID")
        super().__init__(validated_id)
        self.__order_id = validated_id
        self.__customer_id = validate_id(customer_id, "Customer ID")
        self.__products = []
        self.__quantities = {}

        if products is not None:
            for item in products:
                if isinstance(item, dict):
                    pid = validate_id(item["product_id"], "Product ID")
                    pname = validate_non_empty(item.get("product_name", pid), "Product name")
                    uprice = validate_non_negative_float(item.get("unit_price", 0.0), "Unit price")
                    self.__products.append(
                        {
                            "product_id": pid,
                            "product_name": pname,
                            "unit_price": uprice,
                        }
                    )
                else:
                    pid = validate_id(str(item), "Product ID")
                    self.__products.append(
                        {
                            "product_id": pid,
                            "product_name": pid,
                            "unit_price": 0.0,
                        }
                    )

        if quantities is not None:
            if isinstance(quantities, dict):
                for pid, qty in quantities.items():
                    clean_pid = validate_id(pid, "Product ID")
                    self.__quantities[clean_pid] = validate_positive_int(qty, "Quantity")
            elif isinstance(quantities, list):
                for idx, qty in enumerate(quantities):
                    if idx < len(self.__products):
                        clean_pid = self.__products[idx]["product_id"]
                        self.__quantities[clean_pid] = validate_positive_int(qty, "Quantity")

        if order_date is None:
            self.__order_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(order_date, datetime):
            self.__order_date = order_date.strftime("%Y-%m-%d %H:%M:%S")
        else:
            self.__order_date = validate_non_empty(str(order_date), "Order date")

        self.__status = validate_order_status(status)
        if self.__products and self.__quantities:
            self.__total_amount = self.recalculate_total()
        else:
            self.__total_amount = validate_non_negative_float(total_amount, "Total amount")

    def get_order_id(self):
        """Return the order ID."""
        return self.__order_id

    def get_customer_id(self):
        """Return the customer ID associated with this order."""
        return self.__customer_id

    def get_products(self):
        """Return a copy of the order's product list."""
        return [dict(item) for item in self.__products]

    def get_quantities(self):
        """Return a copy of the product_id -> quantity mapping."""
        return dict(self.__quantities)

    def get_total_amount(self):
        """Return the order total amount."""
        return self.__total_amount

    def get_order_date(self):
        """Return the formatted order date string."""
        return self.__order_date

    def get_status(self):
        """Return current order status ('Pending', 'Confirmed', 'Cancelled')."""
        return self.__status

    def set_status(self, status):
        """Validate and update order status."""
        self.__status = validate_order_status(status)

    def set_order_date(self, order_date):
        """Update order date string."""
        if isinstance(order_date, datetime):
            self.__order_date = order_date.strftime("%Y-%m-%d %H:%M:%S")
        else:
            self.__order_date = validate_non_empty(str(order_date), "Order date")

    def is_empty(self):
        """Return True if the order has no line items."""
        return len(self.__products) == 0

    def has_product(self, product_id):
        """Return True if the given product_id is already in the order."""
        clean_pid = validate_id(product_id, "Product ID")
        return clean_pid in self.__quantities

    def get_product_quantity(self, product_id):
        """Return current quantity of a product in this order (0 if absent)."""
        clean_pid = validate_id(product_id, "Product ID")
        return self.__quantities.get(clean_pid, 0)

    def add_item(self, product_id, product_name, unit_price, quantity):
        """Add a product or increment its quantity in the order."""
        clean_pid = validate_id(product_id, "Product ID")
        clean_name = validate_non_empty(product_name, "Product name")
        clean_price = validate_non_negative_float(unit_price, "Unit price")
        clean_qty = validate_positive_int(quantity, "Quantity")

        if clean_pid in self.__quantities:
            self.__quantities[clean_pid] += clean_qty
            for item in self.__products:
                if item["product_id"] == clean_pid:
                    item["product_name"] = clean_name
                    item["unit_price"] = clean_price
                    break
        else:
            self.__products.append(
                {
                    "product_id": clean_pid,
                    "product_name": clean_name,
                    "unit_price": clean_price,
                }
            )
            self.__quantities[clean_pid] = clean_qty

        return self.recalculate_total()

    def set_item_quantity(self, product_id, new_quantity):
        """Replace the quantity of an existing product in the order."""
        clean_pid = validate_id(product_id, "Product ID")
        clean_qty = validate_positive_int(new_quantity, "Quantity")
        if clean_pid not in self.__quantities:
            raise InvalidInputError(f"Product '{clean_pid}' is not in order '{self.__order_id}'.")
        self.__quantities[clean_pid] = clean_qty
        return self.recalculate_total()

    def remove_item(self, product_id):
        """Remove a product line item from the order."""
        clean_pid = validate_id(product_id, "Product ID")
        if clean_pid not in self.__quantities:
            raise InvalidInputError(f"Product '{clean_pid}' is not in order '{self.__order_id}'.")
        del self.__quantities[clean_pid]
        self.__products = [item for item in self.__products if item["product_id"] != clean_pid]
        return self.recalculate_total()

    def recalculate_total(self):
        """Compute total order amount from line items using reduce."""
        if not self.__products:
            self.__total_amount = 0.0
            return self.__total_amount
        line_totals = [
            item["unit_price"] * self.__quantities.get(item["product_id"], 0)
            for item in self.__products
        ]
        self.__total_amount = round(reduce(lambda acc, val: acc + val, line_totals, 0.0), 2)
        return self.__total_amount

    def get_line_items(self):
        """Return detailed line items including quantity and subtotal."""
        items = []
        for item in self.__products:
            pid = item["product_id"]
            qty = self.__quantities.get(pid, 0)
            unit_price = item["unit_price"]
            items.append(
                {
                    "product_id": pid,
                    "product_name": item["product_name"],
                    "quantity": qty,
                    "unit_price": round(unit_price, 2),
                    "subtotal": round(unit_price * qty, 2),
                }
            )
        return items

    def to_dict(self):
        """Convert order to dictionary for JSON/DB persistence."""
        return {
            "order_id": self.__order_id,
            "customer_id": self.__customer_id,
            "products": self.get_products(),
            "quantities": self.get_quantities(),
            "total_amount": round(float(self.__total_amount), 2),
            "order_date": self.__order_date,
            "status": self.__status,
        }

    def from_dict(cls, data):
        """Construct an Order instance from a dictionary."""
        return cls(
            order_id=data["order_id"],
            customer_id=data["customer_id"],
            products=data.get("products", []),
            quantities=data.get("quantities", {}),
            total_amount=data.get("total_amount", 0.0),
            order_date=data.get("order_date"),
            status=data.get("status", "Pending"),
        )

    from_dict = classmethod(from_dict)

    def __str__(self):
        return (
            f"[{self.__order_id}] Customer: {self.__customer_id} | "
            f"Items: {len(self.__products)} | Total: {self.__total_amount:.2f} | "
            f"Status: {self.__status} | Date: {self.__order_date}"
        )
