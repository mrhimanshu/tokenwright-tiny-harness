from datetime import datetime, timezone

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    A repeat of a key that already placed an order returns that order, with no
    new stock change or event. Reusing a key for a different request is an error.
    """
    if idempotency_key:
        # Checked before stock: the first attempt may have taken the last units.
        original = store.find_order_by_key(idempotency_key)
        if original:
            same_request = (
                original.customer_id == customer_id
                and original.region == region
                and {li.sku: li.qty for li in original.items} == cart
            )
            if not same_request:
                raise ValidationError("idempotency key was already used for a different order")
            return original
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
    if idempotency_key:
        store.save_idempotency_key(idempotency_key, order.id)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
