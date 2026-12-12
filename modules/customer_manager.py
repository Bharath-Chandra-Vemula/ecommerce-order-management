"""Customer registration, lookup, and profile management."""

from modules.exceptions import DuplicateRecordError, RecordNotFoundError
from modules.models import Customer
from modules.validators import validate_email, validate_id, validate_non_empty


class CustomerManager:
    """Manages customer records and synchronization with MySQL and JSON."""

    def __init__(self, file_handler, db_handler=None):
        self.__file_handler = file_handler
        self.__db_handler = db_handler
        self.__customers = {}
        self.load_customers()

    def load_customers(self):
        """Load customers from MySQL if connected, otherwise from JSON storage."""
        self.__customers = {}
        if self.__db_handler is not None and self.__db_handler.is_connected():
            rows = self.__db_handler.fetch_all_customers()
        else:
            rows = self.__file_handler.load_customers()

        for row in rows:
            customer = Customer.from_dict(row)
            self.__customers[customer.get_customer_id()] = customer

    def sync_to_json(self):
        """Write current customer records to data/customers.json."""
        records = [
            cust.to_dict()
            for cust in sorted(
                self.__customers.values(), key=lambda c: c.get_customer_id()
            )
        ]
        self.__file_handler.save_customers(records)

    def __ensure_unique_email(self, email, exclude_customer_id=None):
        """Ensure no other customer already uses the same email address."""
        clean_email = validate_email(email)
        for cid, existing in self.__customers.items():
            if exclude_customer_id and cid == exclude_customer_id:
                continue
            if existing.get_email().lower() == clean_email:
                raise DuplicateRecordError(
                    f"Email '{clean_email}' is already registered to customer '{cid}'."
                )

    def register_customer(self, customer_id, name, email, mobile, address):
        """Register a new customer after enforcing unique ID and email."""
        clean_id = validate_id(customer_id, "Customer ID")
        if clean_id in self.__customers:
            raise DuplicateRecordError(
                f"Customer with ID '{clean_id}' already exists."
            )

        self.__ensure_unique_email(email)
        customer = Customer(clean_id, name, email, mobile, address)

        if self.__db_handler is not None and self.__db_handler.is_connected():
            self.__db_handler.insert_customer(customer.to_dict())

        self.__customers[clean_id] = customer
        self.sync_to_json()
        return customer

    def get_customer(self, customer_id):
        """Retrieve a customer by ID or raise RecordNotFoundError."""
        clean_id = validate_id(customer_id, "Customer ID")
        if clean_id not in self.__customers:
            raise RecordNotFoundError(f"Customer '{clean_id}' was not found.")
        return self.__customers[clean_id]

    def get_all_customers(self):
        """Return all customers sorted by customer_id."""
        return sorted(self.__customers.values(), key=lambda c: c.get_customer_id())

    def search_customers(self, keyword):
        """Search customers case-insensitively by ID, name, email, or mobile."""
        term = validate_non_empty(keyword, "Search keyword")
        matches = list(
            filter(lambda cust: cust.matches_keyword(term), self.__customers.values())
        )
        return sorted(matches, key=lambda c: c.get_customer_id())

    def update_customer(
        self, customer_id, name=None, email=None, mobile=None, address=None
    ):
        """Update specified customer details and persist changes."""
        customer = self.get_customer(customer_id)
        old_state = customer.to_dict()

        if email is not None:
            self.__ensure_unique_email(email, exclude_customer_id=customer.get_customer_id())

        customer.update_details(
            name=name,
            email=email,
            mobile=mobile,
            address=address,
        )

        try:
            if self.__db_handler is not None and self.__db_handler.is_connected():
                self.__db_handler.update_customer(customer.to_dict())
            self.sync_to_json()
        except Exception:
            customer.update_details(
                name=old_state["name"],
                email=old_state["email"],
                mobile=old_state["mobile"],
                address=old_state["address"],
            )
            raise

        return customer
