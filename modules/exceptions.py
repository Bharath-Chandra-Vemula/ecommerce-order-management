"""Custom exception hierarchy for the E-Commerce Product & Order Management System."""


class EcommerceError(Exception):
    """Base exception class for all application-specific errors."""

    def __init__(self, message="An e-commerce application error occurred."):
        super().__init__(message)
        self.message = message

    def __str__(self):
        return self.message


class DuplicateRecordError(EcommerceError):
    """Raised when attempting to create a record with an existing unique identifier."""

    def __init__(self, message="A record with this identifier already exists."):
        super().__init__(message)


class RecordNotFoundError(EcommerceError):
    """Raised when a requested product, customer, or order cannot be found."""

    def __init__(self, message="The requested record was not found."):
        super().__init__(message)


class InsufficientStockError(EcommerceError):
    """Raised when requested order quantity exceeds available product stock."""

    def __init__(self, message="Insufficient stock available for the requested operation."):
        super().__init__(message)


class InvalidInputError(EcommerceError):
    """Raised when user input fails validation rules."""

    def __init__(self, message="Invalid input provided."):
        super().__init__(message)


class EmptyOrderError(EcommerceError):
    """Raised when attempting to confirm an order that contains no products."""

    def __init__(self, message="Cannot confirm an empty order."):
        super().__init__(message)


class OrderStateError(EcommerceError):
    """Raised when an operation is invalid for the order's current status."""

    def __init__(self, message="Operation not allowed for the current order status."):
        super().__init__(message)


class DatabaseError(EcommerceError):
    """Raised when a MySQL database operation fails."""

    def __init__(self, message="A database error occurred."):
        super().__init__(message)
