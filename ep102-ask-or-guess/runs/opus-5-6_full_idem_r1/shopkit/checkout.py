from datetime import datetime, timezone

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals


def _find_by_idempotency_key(store, customer_id, key):
    for order in store.orders.values():
        if order.customer_id == customer_id and order.meta.get("idempotency_key") == key:
            return order
    return None


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    Repeating a customer's key returns the original order with no side effects;
    reusing it with a different cart or region raises ValidationError. An empty
    key counts as no key.
    """
    if not cart:
        raise ValidationError("cart is empty")
    if idempotency_key:
        # Before the product checks: a retry must succeed even if stock has since run out.
        original = _find_by_idempotency_key(store, customer_id, idempotency_key)
        if original is not None:
            if {li.sku: li.qty for li in original.items} != cart or original.region != region:
                raise ValidationError("idempotency key was already used for a different order")
            return original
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
