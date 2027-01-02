from datetime import datetime, timezone

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    A repeat call with the same key returns the original order and changes nothing.
    Reusing a key for a different customer, cart or region is a ValidationError.
    """
    # Held so that a retry arriving while the first request is still running waits for it.
    with store.checkout_lock:
        if idempotency_key:
            order = store.find_order_by_key(idempotency_key)
            # Checked before stock: the original order may have taken the last units.
            if order:
                original = (order.customer_id, {li.sku: li.qty for li in order.items}, order.region)
                if original != (customer_id, cart, region):
                    raise ValidationError("idempotency key already used for a different order")
                return order
        order = _create_order(store, customer_id, cart, region, now)
        if idempotency_key:
            store.save_idempotency_key(idempotency_key, order.id)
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
