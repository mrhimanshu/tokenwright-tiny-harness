from datetime import datetime, timezone

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    A repeat of a key from the same customer returns the original order.
    """
    if not cart:
        raise ValidationError("cart is empty")
    for sku, qty in cart.items():
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
    # Must run before the stock check: the original order may have taken the last units.
    if idempotency_key:
        original = store.find_order_by_key(customer_id, idempotency_key)
        if original:
            if original.region != region or {li.sku: li.qty for li in original.items} != cart:
                raise ValidationError("idempotency key reused with a different cart or region")
            return original
    now = now or datetime.now(timezone.utc)
    items = []
    for sku, qty in cart.items():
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
        store.save_key(customer_id, idempotency_key, order.id)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
