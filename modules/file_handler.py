"""JSON file persistence handler for products, customers, and orders."""

import json
import os
from modules.exceptions import EcommerceError


class FileHandler:
    """Manages reading and writing JSON data files inside the data/ directory."""

    def __init__(self, data_dir=None):
        if data_dir is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            data_dir = os.path.join(base_dir, "data")
        self.__data_dir = data_dir
        self.__products_file = os.path.join(self.__data_dir, "products.json")
        self.__customers_file = os.path.join(self.__data_dir, "customers.json")
        self.__orders_file = os.path.join(self.__data_dir, "orders.json")
        self.__ensure_data_files()

    def get_data_dir(self):
        """Return the configured JSON data directory path."""
        return self.__data_dir

    def __ensure_data_files(self):
        """Create data directory and empty JSON files if they do not exist."""
        try:
            os.makedirs(self.__data_dir, exist_ok=True)
            for file_path in (
                self.__products_file,
                self.__customers_file,
                self.__orders_file,
            ):
                if not os.path.exists(file_path):
                    with open(file_path, "w", encoding="utf-8") as file_obj:
                        json.dump([], file_obj, indent=4)
        except OSError as exc:
            raise EcommerceError(f"Failed to initialize JSON storage directory: {exc}")

    def __read_json_list(self, file_path):
        """Read a JSON array from disk safely."""
        try:
            if not os.path.exists(file_path):
                return []
            with open(file_path, "r", encoding="utf-8") as file_obj:
                content = file_obj.read().strip()
                if not content:
                    return []
                data = json.loads(content)
                if not isinstance(data, list):
                    raise EcommerceError(
                        f"Expected a JSON list in '{file_path}', found {type(data).__name__}."
                    )
                return data
        except (OSError, json.JSONDecodeError) as exc:
            raise EcommerceError(f"Error reading JSON file '{file_path}': {exc}")

    def __write_json_list(self, file_path, records):
        """Write a list of dictionaries to a JSON file cleanly."""
        try:
            os.makedirs(self.__data_dir, exist_ok=True)
            with open(file_path, "w", encoding="utf-8") as file_obj:
                json.dump(records, file_obj, indent=4)
        except (OSError, TypeError) as exc:
            raise EcommerceError(f"Error writing JSON file '{file_path}': {exc}")

    def load_products(self):
        """Load product dictionaries from data/products.json."""
        return self.__read_json_list(self.__products_file)

    def save_products(self, products_data):
        """Save product dictionaries to data/products.json."""
        self.__write_json_list(self.__products_file, products_data)

    def load_customers(self):
        """Load customer dictionaries from data/customers.json."""
        return self.__read_json_list(self.__customers_file)

    def save_customers(self, customers_data):
        """Save customer dictionaries to data/customers.json."""
        self.__write_json_list(self.__customers_file, customers_data)

    def load_orders(self):
        """Load order dictionaries from data/orders.json."""
        return self.__read_json_list(self.__orders_file)

    def save_orders(self, orders_data):
        """Save order dictionaries to data/orders.json."""
        self.__write_json_list(self.__orders_file, orders_data)

    def sync_all(self, products_data, customers_data, orders_data):
        """Persist all three collections to JSON files."""
        self.save_products(products_data)
        self.save_customers(customers_data)
        self.save_orders(orders_data)
