from datetime import datetime, timedelta, timezone

from . import config, events
from .errors import OutOfStock, ValidationError
from .models import IdempotencyRecord, LineItem, Order
from .pricing import compute_totals


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    A repeat of a successful request (same customer and key) returns the original order
    without changing anything; reusing the key with another cart or region is an error.
    Failed attempts are not remembered, so they can be retried with the same key.
    """
    if not cart:
        raise ValidationError("cart is empty")
    now = now or datetime.now(timezone.utc)
    if idempotency_key:
        seen = store.get_idempotency(customer_id, idempotency_key)
        if seen and now - seen.created_at < timedelta(hours=config.IDEMPOTENCY_TTL_HOURS):
            if (seen.cart, seen.region) != (cart, region):
                raise ValidationError("idempotency key reused with a different cart or region")
            return store.get_order(seen.order_id)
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
    if idempotency_key:
        record = IdempotencyRecord(order.id, dict(cart), region, now)
        store.save_idempotency(customer_id, idempotency_key, record)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
