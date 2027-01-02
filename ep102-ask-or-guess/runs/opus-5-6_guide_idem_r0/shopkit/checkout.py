from datetime import datetime, timezone

from . import events
from .errors import IdempotencyConflict, OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    Retrying with the same key returns the original order with no further side effects;
    reusing it for a different customer, cart or region raises IdempotencyConflict.
    Failed attempts don't use up the key. A missing or empty key means no deduplication.
    """
    if not idempotency_key:
        return _create_order(store, customer_id, cart, region, now, None)
    with store.idempotency_lock(idempotency_key):
        order = store.find_order_by_idempotency_key(idempotency_key)
        if order is None:
            return _create_order(store, customer_id, cart, region, now, idempotency_key)
        original = (order.customer_id, {li.sku: li.qty for li in order.items}, order.region)
        if original != (customer_id, cart, region):
            raise IdempotencyConflict("Idempotency-Key was already used for a different request")
        return order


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
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot,
                  idempotency_key=idempotency_key)
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
