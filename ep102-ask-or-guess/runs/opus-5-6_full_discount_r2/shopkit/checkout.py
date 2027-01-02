from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from . import config, events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .pricing import compute_totals, find_discount

FIRST_ORDER_CODE = "WELCOME15"


def _resolve_code(store, customer_id, code, now):
    """Return the config.DISCOUNTS entry for `code`, or raise ValidationError."""
    order_date = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    name, entry = find_discount(code, order_date)
    if name == FIRST_ORDER_CODE and any(o.customer_id == customer_id for o in store.orders.values()):
        raise ValidationError(f"promo code {name!r} is for first orders only")
    return entry


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    code is an optional promo code from config.DISCOUNTS, taken off before tax.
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
    entry = None if code is None else _resolve_code(store, customer_id, code, now)
    subtotal, discount, tax, tot = compute_totals(items, region, entry)
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot, discount=discount)
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
