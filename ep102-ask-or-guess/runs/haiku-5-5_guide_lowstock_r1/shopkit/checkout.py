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
    crossed = []  # (product, stock_before) for lines that drop to/below reorder_level
    for li in items:
        p = store.get_product(li.sku)
        before = p.stock
        p.stock -= li.qty
        # Alert only on the sale that crosses the threshold (above -> at/below),
        # so a product that stays low doesn't re-alert on every order.
        if before > p.reorder_level >= p.stock:
            crossed.append((p, before))
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot)
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    for p, before in crossed:
        events.emit(
            "stock.low",
            sku=p.sku,
            product_name=p.name,
            stock=p.stock,
            reorder_level=p.reorder_level,
            stock_before=before,
            order_id=order.id,
        )
    return order
