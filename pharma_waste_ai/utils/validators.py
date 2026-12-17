"""Input validation helpers for forms and API payloads."""


def parse_float(value, field_name: str, min_val: float | None = None, max_val: float | None = None) -> float:
    """Parse and range-check a floating-point input."""
    try:
        num = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a valid number.") from exc
    if min_val is not None and num < min_val:
        raise ValueError(f"{field_name} must be at least {min_val}.")
    if max_val is not None and num > max_val:
        raise ValueError(f"{field_name} must be at most {max_val}.")
    return num


def parse_int(value, field_name: str, min_val: int | None = None, max_val: int | None = None) -> int:
    """Parse and range-check an integer input."""
    try:
        num = int(float(value)) if isinstance(value, str) and "." in value else int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a valid integer.") from exc
    if min_val is not None and num < min_val:
        raise ValueError(f"{field_name} must be at least {min_val}.")
    if max_val is not None and num > max_val:
        raise ValueError(f"{field_name} must be at most {max_val}.")
    return num


def require_non_empty(value, field_name: str, max_len: int = 2000) -> str:
    """Validate a non-empty string input and strip whitespace."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} is required.")
    cleaned = value.strip()
    if len(cleaned) > max_len:
        raise ValueError(f"{field_name} must be at most {max_len} characters.")
    return cleaned
