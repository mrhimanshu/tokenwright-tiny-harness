from datetime import datetime, timezone

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    Repeating a customer's key with the same cart and region returns the original order
    as it stands now (even if cancelled) and changes nothing; with a different cart or
    region it raises ValidationError. Failed attempts don't use up the key.
    """
    if not cart:
        raise ValidationError("cart is empty")
    if not idempotency_key:
        return _create_order(store, customer_id, cart, region, now)
    with store.idempotency_lock(customer_id, idempotency_key):
        existing = store.find_order_by_key(customer_id, idempotency_key)
        if existing is None:
            return _create_order(store, customer_id, cart, region, now, idempotency_key)
        if existing.region != region or {li.sku: li.qty for li in existing.items} != cart:
            raise ValidationError("idempotency key was already used for a different order")
        return existing


def _create_order(store, customer_id, cart, region, now, idempotency_key=None):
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
