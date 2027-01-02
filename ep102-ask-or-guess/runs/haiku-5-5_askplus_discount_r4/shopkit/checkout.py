from datetime import date, datetime, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .money import Money
from .pricing import compute_totals


def _discount_for(store, code, customer_id, subtotal, now):
    """Return the Money discount for a promo code, or raise ValidationError."""
    rule = config.DISCOUNTS.get(code)
    if rule is None:
        raise ValidationError(f"unknown promo code {code!r}")
    local_day = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if local_day > date.fromisoformat(rule["expires"]):
        raise ValidationError(f"promo code {code!r} has expired")
    if code == "WELCOME15" and any(o.customer_id == customer_id for o in store.orders.values()):
        raise ValidationError(f"promo code {code!r} is only valid on a first order")
    if rule["kind"] == "percent":
        discount = subtotal.times_rate(Decimal(rule["value"]) / 100)
    elif rule["kind"] == "fixed":
        discount = Money.from_str(rule["value"])
    else:
        raise ValidationError(f"promo code {code!r} is misconfigured")
    # A discount can never exceed the order subtotal, so totals never go negative.
    return min(discount, subtotal)


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    code is an optional promo code (see config.DISCOUNTS). Invalid codes raise
    ValidationError before any stock is taken.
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
        gross = compute_totals(items, region)[0]
        discount = _discount_for(store, code, customer_id, gross, now)
    subtotal, tax, tot = compute_totals(items, region, discount)
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot)
    if code is not None:
        order.meta["promo_code"] = code
        order.meta["discount"] = discount.plain()
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
