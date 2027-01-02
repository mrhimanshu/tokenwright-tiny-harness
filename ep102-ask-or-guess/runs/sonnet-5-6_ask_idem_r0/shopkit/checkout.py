from datetime import datetime, timezone
from threading import Lock

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals


# A retry can arrive while the first request is still running, so the key lookup
# and the save have to happen as one step. This only covers a single process.
_order_lock = Lock()


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    Repeating a key returns the original order without touching stock or emitting
    events. Reusing a key for a different request raises ValidationError.
    """
    with _order_lock:
        if idempotency_key:
            existing = store.find_order_by_key(idempotency_key)
            if existing:
                previous = (existing.customer_id, {li.sku: li.qty for li in existing.items}, existing.region)
                if previous != (customer_id, cart, region):
                    raise ValidationError("idempotency key was already used for a different order")
                return existing
        return _create_order(store, customer_id, cart, region, now, idempotency_key)


def _create_order(store, customer_id, cart, region, now, idempotency_key):
    if not cart:
        raise ValidationError("cart is empty")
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
    if idempotency_key:
        order.meta["idempotency_key"] = idempotency_key
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
