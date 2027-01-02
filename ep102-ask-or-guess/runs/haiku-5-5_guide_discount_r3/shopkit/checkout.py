from datetime import datetime, timezone

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals
from .promo import line_discounts


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    code is an optional promo code (see shopkit.promo). An unknown or expired code
    raises ValidationError before anything is reserved.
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
    code, discounts = line_discounts(items, code, now)
    subtotal, discount, tax, tot = compute_totals(items, region, discounts)
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(
        store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot,
        discount=discount, code=code,
    )
    store.save_order(order)
    events.emit(
        "order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain(),
        code=code, discount=discount.plain(),
    )
    return order
