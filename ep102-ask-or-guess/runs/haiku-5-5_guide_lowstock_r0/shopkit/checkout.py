from datetime import datetime, timezone

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    """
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
    before = {li.sku: store.get_product(li.sku).stock for li in items}
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot)
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    for li in items:
        p = store.get_product(li.sku)
        # Alert only on the checkout that crosses down to reorder_level, so a
        # product sitting low doesn't re-alert on every sale. A restock lifts
        # stock above the level again, which re-arms the alert.
        if before[li.sku] > p.reorder_level >= p.stock:
            events.emit(
                "stock.low",
                sku=p.sku,
                stock=p.stock,
                reorder_level=p.reorder_level,
                qty_sold=li.qty,
                order_id=order.id,
            )
    return order
