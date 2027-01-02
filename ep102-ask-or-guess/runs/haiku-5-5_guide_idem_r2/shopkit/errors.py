class ShopError(Exception):
    """Base class for every error shopkit raises on purpose."""


class ValidationError(ShopError):
    """Bad input from a caller (the API turns this into HTTP 400)."""


class NotFound(ShopError):
    """Unknown id (HTTP 404)."""


class OutOfStock(ValidationError):
    pass


class IdempotencyConflict(ValidationError):
    """Idempotency-Key was already used for a different request."""
