import threading
from datetime import datetime, timezone

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals

# A retry can arrive while the first request is still running. This only covers
# threads in one process.
_lock = threading.Lock()


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    Keys are per customer and never expire. Repeating a key with the same cart and
    region returns the original order; with a different cart or region it raises
    ValidationError. A failed attempt does not use up the key.
    """
    with _lock:
        if idempotency_key:
            original = store.find_order_by_key(customer_id, idempotency_key)
            if original:
                if region != original.region or cart != {li.sku: li.qty for li in original.items}:
                    raise ValidationError("idempotency key was already used for a different order")
                return original
        order = _create_order(store, customer_id, cart, region, now)
        if idempotency_key:
            store.save_idempotency_key(customer_id, idempotency_key, order.id)
        return order


def _create_order(store, customer_id, cart, region, now):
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
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
