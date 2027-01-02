import threading
from datetime import datetime, timezone

from . import events
from .errors import IdempotencyConflict, OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals

# Serializes order placement so two concurrent requests carrying the same
# Idempotency-Key cannot both pass the lookup and both create an order.
# In-memory stopgap: the Postgres store needs a unique constraint on the key.
_placement_lock = threading.Lock()


def _fingerprint(customer_id, cart, region):
    """What makes two requests "the same request" for idempotency purposes."""
    return (
        customer_id,
        region,
        tuple(sorted((str(sku), repr(qty)) for sku, qty in cart.items())),
    )


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    - Same key + same request: returns the order created the first time. Nothing
      is re-created, no stock is taken again, no event is emitted again.
    - Same key + different request: raises IdempotencyConflict.
    - A failed attempt (e.g. OutOfStock) records nothing, so a retry can succeed.
    """
    if not cart:
        raise ValidationError("cart is empty")

    with _placement_lock:
        if idempotency_key is None:
            return _create_order(store, customer_id, cart, region, now)

        fp = _fingerprint(customer_id, cart, region)
        seen = store.idempotency.get(idempotency_key)
        if seen is not None:
            prev_fp, prev_order_id = seen
            if prev_fp != fp:
                raise IdempotencyConflict(
                    f"Idempotency-Key {idempotency_key!r} was already used for a different request"
                )
            return store.get_order(prev_order_id)

        order = _create_order(store, customer_id, cart, region, now)
        store.idempotency[idempotency_key] = (fp, order.id)
        return order


def _create_order(store, customer_id, cart, region, now):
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
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
