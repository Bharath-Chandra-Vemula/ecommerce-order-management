"""Input validation helpers using regular expressions and type checks."""

import re
from modules.exceptions import InvalidInputError


EMAIL_PATTERN = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
MOBILE_PATTERN = r"^[6-9]\d{9}$"
ID_PATTERN = r"^[A-Za-z][A-Za-z0-9_-]{1,19}$"
VALID_ORDER_STATUSES = ("Pending", "Confirmed", "Cancelled")


def validate_non_empty(value, field_name="Field"):
    """Ensure a string value is non-empty after stripping whitespace."""
    if not isinstance(value, str) or not value.strip():
        raise InvalidInputError(f"{field_name} cannot be empty.")
    return value.strip()


def validate_id(value, field_name="ID"):
    """Validate an entity ID (e.g., P101, C101, O101)."""
    cleaned = validate_non_empty(value, field_name)
    if not re.match(ID_PATTERN, cleaned):
        raise InvalidInputError(
            f"{field_name} must start with a letter and be 2-20 characters "
            "(letters, digits, '-' or '_')."
        )
    return cleaned.upper()


def validate_email(email):
    """Validate email format against standard regex pattern."""
    cleaned = validate_non_empty(email, "Email")
    if not re.match(EMAIL_PATTERN, cleaned):
        raise InvalidInputError(
            "Invalid email format. Example: customer@example.com"
        )
    return cleaned.lower()


def validate_mobile(mobile):
    """Validate a 10-digit Indian mobile number starting with 6-9."""
    cleaned = validate_non_empty(mobile, "Mobile number")
    if not re.match(MOBILE_PATTERN, cleaned):
        raise InvalidInputError(
            "Invalid mobile number. Must be 10 digits starting with 6, 7, 8, or 9."
        )
    return cleaned


def validate_non_negative_float(value, field_name="Amount"):
    """Parse and validate a non-negative floating-point value."""
    try:
        num = float(value)
    except (TypeError, ValueError):
        raise InvalidInputError(f"{field_name} must be a valid number.")
    if num < 0:
        raise InvalidInputError(f"{field_name} cannot be negative.")
    return round(num, 2)


def validate_non_negative_int(value, field_name="Quantity"):
    """Parse and validate a non-negative integer value."""
    try:
        if isinstance(value, bool):
            raise ValueError("Boolean is not a valid integer.")
        if isinstance(value, str):
            cleaned = value.strip()
            if not cleaned or ("." in cleaned):
                raise ValueError("Must be a whole integer.")
            num = int(cleaned)
        elif isinstance(value, float):
            if not value.is_integer():
                raise ValueError("Must be a whole integer.")
            num = int(value)
        else:
            num = int(value)
    except (TypeError, ValueError):
        raise InvalidInputError(f"{field_name} must be a valid whole number.")
    if num < 0:
        raise InvalidInputError(f"{field_name} cannot be negative.")
    return num


def validate_positive_int(value, field_name="Quantity"):
    """Parse and validate a strictly positive integer (> 0)."""
    num = validate_non_negative_int(value, field_name)
    if num <= 0:
        raise InvalidInputError(f"{field_name} must be greater than zero.")
    return num


def validate_order_status(status):
    """Validate order status against allowed lifecycle values."""
    cleaned = validate_non_empty(status, "Order status").title()
    if cleaned not in VALID_ORDER_STATUSES:
        raise InvalidInputError(
            f"Invalid order status '{status}'. Allowed: {', '.join(VALID_ORDER_STATUSES)}."
        )
    return cleaned
