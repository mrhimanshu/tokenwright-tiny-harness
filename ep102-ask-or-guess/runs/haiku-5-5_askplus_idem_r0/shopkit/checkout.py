from datetime import datetime, timezone

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    """
    if not cart:
        raise ValidationError("cart is empty")
    fingerprint = (tuple(sorted(cart.items())), region)
    if idempotency_key is not None:
        seen = store.get_idempotent(customer_id, idempotency_key)
        if seen is not None:
            seen_fingerprint, order_id = seen
            if seen_fingerprint != fingerprint:
                raise ValidationError("Idempotency-Key was already used for a different order")
            # Replay of a request we already processed: return the original order,
            # without touching stock or emitting order.placed again.
            return store.get_order(order_id)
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
    if idempotency_key is not None:
        store.remember_idempotent(customer_id, idempotency_key, fingerprint, order.id)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
