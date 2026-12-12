"""Product catalog management business logic."""

from modules.exceptions import DuplicateRecordError, OrderStateError, RecordNotFoundError
from modules.models import Product
from modules.validators import validate_id, validate_non_empty


class ProductManager:
    """Manages product CRUD operations, stock updates, and persistence sync."""

    def __init__(self, file_handler, db_handler=None):
        self.__file_handler = file_handler
        self.__db_handler = db_handler
        self.__products = {}
        self.load_products()

    def load_products(self):
        """Load products from MySQL if connected, otherwise from JSON storage."""
        self.__products = {}
        if self.__db_handler is not None and self.__db_handler.is_connected():
            rows = self.__db_handler.fetch_all_products()
        else:
            rows = self.__file_handler.load_products()

        for row in rows:
            product = Product.from_dict(row)
            self.__products[product.get_product_id()] = product

    def sync_to_json(self):
        """Write current product catalog state to data/products.json."""
        records = [
            prod.to_dict()
            for prod in sorted(
                self.__products.values(), key=lambda p: p.get_product_id()
            )
        ]
        self.__file_handler.save_products(records)

    def add_product(self, product_id, product_name, category, price, stock_quantity):
        """Create and persist a new product after enforcing uniqueness and validation."""
        clean_id = validate_id(product_id, "Product ID")
        if clean_id in self.__products:
            raise DuplicateRecordError(
                f"Product with ID '{clean_id}' already exists."
            )

        product = Product(clean_id, product_name, category, price, stock_quantity)
        if self.__db_handler is not None and self.__db_handler.is_connected():
            self.__db_handler.insert_product(product.to_dict())

        self.__products[clean_id] = product
        self.sync_to_json()
        return product

    def get_product(self, product_id):
        """Retrieve a single product by ID or raise RecordNotFoundError."""
        clean_id = validate_id(product_id, "Product ID")
        if clean_id not in self.__products:
            raise RecordNotFoundError(f"Product '{clean_id}' was not found.")
        return self.__products[clean_id]

    def get_all_products(self):
        """Return all products sorted by product_id."""
        return sorted(self.__products.values(), key=lambda p: p.get_product_id())

    def search_products(self, keyword):
        """Search products case-insensitively by ID, name, or category."""
        term = validate_non_empty(keyword, "Search keyword")
        matches = list(
            filter(lambda prod: prod.matches_keyword(term), self.__products.values())
        )
        return sorted(matches, key=lambda p: p.get_product_id())

    def update_product(
        self,
        product_id,
        product_name=None,
        category=None,
        price=None,
        stock_quantity=None,
    ):
        """Update specified fields of an existing product and persist changes."""
        product = self.get_product(product_id)
        old_state = product.to_dict()

        product.update_details(
            product_name=product_name,
            category=category,
            price=price,
            stock_quantity=stock_quantity,
        )

        try:
            if self.__db_handler is not None and self.__db_handler.is_connected():
                self.__db_handler.update_product(product.to_dict())
            self.sync_to_json()
        except Exception:
            product.update_details(
                product_name=old_state["product_name"],
                category=old_state["category"],
                price=old_state["price"],
                stock_quantity=old_state["stock_quantity"],
            )
            raise

        return product

    def remove_product(self, product_id, orders=None):
        """Remove a product if it is not referenced by any existing order."""
        product = self.get_product(product_id)
        clean_id = product.get_product_id()

        if orders is not None:
            for order in orders:
                if order.has_product(clean_id):
                    raise OrderStateError(
                        f"Cannot remove product '{clean_id}' because it is referenced "
                        f"in order '{order.get_order_id()}'."
                    )

        if self.__db_handler is not None and self.__db_handler.is_connected():
            self.__db_handler.delete_product(clean_id)

        del self.__products[clean_id]
        self.sync_to_json()
        return product

    def get_stock_summary(self):
        """Return stock levels for all products as a list of dictionaries."""
        return [
            {
                "product_id": prod.get_product_id(),
                "product_name": prod.get_product_name(),
                "category": prod.get_category(),
                "stock_quantity": prod.get_stock_quantity(),
                "price": prod.get_price(),
            }
            for prod in self.get_all_products()
        ]
