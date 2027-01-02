from datetime import datetime, timezone

from . import events
from .errors import IdempotencyConflict, OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    Repeating a successful request with the same key returns the original order without
    creating anything, taking stock or emitting events. Reusing the key with a different
    customer, cart or region raises IdempotencyConflict. Failed requests don't use up the key.
    """
    # Held across lookup and save, so a retry that overlaps the original can't slip through.
    with store.order_lock:
        if not idempotency_key:
            return _create_order(store, customer_id, cart, region, now)
        request = (customer_id, dict(cart or {}), region)
        if idempotency_key in store.idempotency_keys:
            original_request, order_id = store.idempotency_keys[idempotency_key]
            if request != original_request:
                raise IdempotencyConflict("Idempotency-Key was already used for a different request")
            return store.get_order(order_id)
        order = _create_order(store, customer_id, cart, region, now)
        store.idempotency_keys[idempotency_key] = (request, order.id)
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
