from datetime import datetime, timezone

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals, find_promo


def _has_ordered(store, customer_id):
    """Cancelled orders don't count."""
    return any(o.customer_id == customer_id and o.status != "cancelled" for o in store.orders.values())


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.

    code is an optional promo code; None or blank means no code. A code that can't be used
    raises ValidationError and no order is placed.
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
    promo_code, promo = None, None
    if code is not None and not (isinstance(code, str) and not code.strip()):
        promo_code, promo = find_promo(code, now)
        if promo.get("first_order_only") and _has_ordered(store, customer_id):
            raise ValidationError(f"promo code {promo_code} is for a first order only")
    subtotal, discount, tax, tot = compute_totals(items, region, promo)
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot,
                  promo_code=promo_code, discount=discount)
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
