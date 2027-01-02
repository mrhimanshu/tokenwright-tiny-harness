import hashlib
import json
import threading
from datetime import datetime, timezone

from . import events
from .errors import IdempotencyConflict, OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals

# Serialises check-then-create for keyed requests so two concurrent deliveries of the
# same Idempotency-Key cannot both create an order. Production (Postgres) should enforce
# this with a unique constraint on the key instead.
_LOCK = threading.Lock()


def _fingerprint(customer_id, cart, region):
    """Stable digest of what the client asked for, used to detect key reuse with a different body."""
    body = {"customer_id": customer_id, "region": region, "cart": cart}
    return hashlib.sha256(json.dumps(body, sort_keys=True, default=repr).encode()).hexdigest()


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    - Same key, same request: returns the order created by the first call. Nothing is
      re-decremented, no event is re-emitted.
    - Same key, different request: raises IdempotencyConflict.
    - Failed attempts are not recorded, so a corrected retry with the same key can succeed.
    """
    if not cart:
        raise ValidationError("cart is empty")
    fp = _fingerprint(customer_id, cart, region)
    with _LOCK:
        if idempotency_key is not None:
            prior = store.get_idempotent(idempotency_key)
            if prior is not None:
                if prior["fingerprint"] != fp:
                    raise IdempotencyConflict(
                        f"Idempotency-Key {idempotency_key!r} was already used for a different request"
                    )
                return store.get_order(prior["order_id"])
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
