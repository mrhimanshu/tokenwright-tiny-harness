from datetime import datetime, timezone

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals


def _find_by_key(store, idempotency_key):
    for order in store.orders.values():
        if order.meta.get("idempotency_key") == idempotency_key:
            return order
    return None


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    A retry with the same key returns the original order and changes nothing; reusing
    a key for a different request is a ValidationError.
    """
    if not cart:
        raise ValidationError("cart is empty")
    if idempotency_key:
        existing = _find_by_key(store, idempotency_key)
        if existing is not None:
            same_cart = {li.sku: li.qty for li in existing.items} == cart
            if not same_cart or existing.customer_id != customer_id or existing.region != region:
                raise ValidationError("idempotency key was already used for a different order")
            return existing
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
