from datetime import datetime, timezone

from . import config, events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .money import total
from .pricing import compute_totals, discount_for


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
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
    discount = None
    if code is not None:
        discount = discount_for(code, total(i.amount for i in items), now)
        # Cancelled orders don't use up a customer's first order.
        if config.DISCOUNTS[code].get("first_order_only") and any(
            o.customer_id == customer_id and o.status != "cancelled" for o in store.orders.values()
        ):
            raise ValidationError(f"promo code {code!r} is for first orders only")
    subtotal, tax, tot = compute_totals(items, region, discount)
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot)
    if code is not None:
        order.promo_code, order.discount = code, discount
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
