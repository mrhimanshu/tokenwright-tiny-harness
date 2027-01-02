from datetime import datetime, timezone

from . import events
from .errors import IdempotencyConflict, OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    A retry with the same key and request returns the original order and changes nothing;
    the same key with a different request raises IdempotencyConflict. Failed attempts
    don't use up the key.
    """
    request = {"customer_id": customer_id, "cart": dict(cart or {}), "region": region}
    if idempotency_key:
        # Before any other check: a retry must succeed even if stock has since run out.
        existing = store.find_order_by_idempotency_key(idempotency_key)
        if existing is not None:
            if existing.meta["idempotency_request"] != request:
                raise IdempotencyConflict(
                    f"idempotency key {idempotency_key!r} was already used for a different request"
                )
            return existing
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
        # Kept on the order so the key and the order are saved together.
        order.meta["idempotency_key"] = idempotency_key
        order.meta["idempotency_request"] = request
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
