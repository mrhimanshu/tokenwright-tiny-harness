import json
from datetime import datetime, timezone

from . import events
from .errors import IdempotencyConflict, OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals


def _fingerprint(customer_id, cart, region):
    """Canonical description of the request, used to tell a true retry from a reused key."""
    return json.dumps(
        {"customer_id": customer_id, "region": region, "cart": cart},
        sort_keys=True, default=str,
    )


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    - Same key + same request: returns the order created by the first call. Nothing
      is created, stock is not touched and no event is emitted again.
    - Same key + different request: raises IdempotencyConflict.
    - A call that fails (e.g. OutOfStock) records no key, so it can be retried later.
    """
    if idempotency_key is not None and not idempotency_key:
        raise ValidationError("Idempotency-Key must not be empty")
    fp = _fingerprint(customer_id, cart, region)

    with store.order_lock:
        if idempotency_key is not None:
            seen = store.get_idempotent(idempotency_key)
            if seen is not None:
                seen_fp, order_id = seen
                if seen_fp != fp:
                    raise IdempotencyConflict(
                        f"Idempotency-Key {idempotency_key!r} was already used for a different request"
                    )
                return store.get_order(order_id)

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
        if idempotency_key is not None:
            store.save_idempotent(idempotency_key, fp, order.id)
        events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
        return order
