from datetime import datetime, timezone

from . import events
from .errors import IdempotencyConflict, OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    Repeating a key with the same customer, cart and region returns the original order
    without touching stock or emitting events. Repeating it with a different request
    raises IdempotencyConflict. A request that failed does not use up its key.
    """
    # Held across lookup and save, so a retry can't overtake the original request.
    with store.checkout_lock:
        request = {"customer_id": customer_id, "cart": dict(cart or {}), "region": region}
        if idempotency_key:
            original = store.find_order_by_idempotency_key(idempotency_key)
            if original:
                if original.meta["request"] != request:
                    raise IdempotencyConflict(
                        f"Idempotency-Key {idempotency_key!r} was already used for a different request"
                    )
                return original
        meta = {"idempotency_key": idempotency_key, "request": request} if idempotency_key else {}
        return _create_order(store, customer_id, cart, region, now, meta)


def _create_order(store, customer_id, cart, region, now, meta):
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
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot, meta=meta)
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
