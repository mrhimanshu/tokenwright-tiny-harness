import hashlib
import json
from datetime import datetime, timezone

from . import events
from .errors import IdempotencyConflict, OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals


def _fingerprint(customer_id, cart, region):
    """Stable digest of what the caller asked for, used to detect key reuse with a different request."""
    body = json.dumps(
        {"customer_id": customer_id, "region": region, "cart": sorted(cart.items())},
        sort_keys=True,
        default=str,
    )
    return hashlib.sha256(body.encode()).hexdigest()


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    A retry with the same key and the same request returns the order from the first
    attempt (no second stock decrement, no second order.placed event). Reusing a key
    for a different request raises IdempotencyConflict.
    """
    if not cart:
        raise ValidationError("cart is empty")

    fingerprint = None
    if idempotency_key:
        fingerprint = _fingerprint(customer_id, cart, region)
        seen = store.get_idempotent(idempotency_key)
        if seen is not None:
            if seen["fingerprint"] != fingerprint:
                raise IdempotencyConflict(
                    f"Idempotency-Key {idempotency_key!r} was already used for a different request"
                )
            return store.get_order(seen["order_id"])

    now = now or datetime.now(timezone.utc)
    items = []
    for sku, qty in cart.items():
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        p = store.get_product(sku)
        if p.stock < qty:
            raise OutOfStock(f"only {p.stock} of {sku!r} left")
        items.append(LineItem(sku, qty, p.price))
    subtotal, tax, tot = compute_totals(items, region)
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot)
    store.save_order(order)
    if idempotency_key:
        store.save_idempotent(idempotency_key, fingerprint, order.id)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
