from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from . import config, events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals, find_discount


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    code is an optional promo code from config.DISCOUNTS.
    """
    if not cart:
        raise ValidationError("cart is empty")
    now = now or datetime.now(timezone.utc)
    promo_code, rule = None, None
    if code is not None:
        # expiry dates are business days, so use the shop's clock rather than UTC
        today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
        promo_code, rule = find_discount(code, today)
        if promo_code == "WELCOME15" and any(o.customer_id == customer_id for o in store.orders.values()):
            raise ValidationError("WELCOME15 is for a first order only")
    items = []
    for sku, qty in cart.items():
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        p = store.get_product(sku)
        if p.stock < qty:
            raise OutOfStock(f"only {p.stock} of {sku!r} left")
        items.append(LineItem(sku, qty, p.price))
    subtotal, discount, tax, tot = compute_totals(items, region, rule)
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot,
                  discount=discount, promo_code=promo_code)
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
