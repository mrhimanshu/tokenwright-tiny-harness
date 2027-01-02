from datetime import datetime, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config, events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .money import Money
from .pricing import compute_totals, tax_rate


def _discount_amount(code, subtotal, now):
    """Return the discount Money for a promo code, or raise ValidationError."""
    rule = config.DISCOUNTS.get(code.strip().upper()) if isinstance(code, str) else None
    if rule is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > datetime.strptime(rule["expires"], "%Y-%m-%d").date():
        raise ValidationError(f"promo code {code!r} has expired")
    if rule["kind"] == "percent":
        amount = subtotal.times_rate(Decimal(rule["value"]) / 100)
    elif rule["kind"] == "fixed":
        amount = Money.from_str(rule["value"])
    else:
        raise ValidationError(f"promo code {code!r} is misconfigured")
    # Never discount below zero.
    return amount if amount < subtotal else subtotal


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    code is an optional promo code from config.DISCOUNTS; it is applied to the subtotal
    and tax is recomputed on the discounted amount.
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
    if code is None:
        subtotal, tax, tot = compute_totals(items, region)
    else:
        subtotal, _, _ = compute_totals(items, region)
        discount = _discount_amount(code, subtotal, now)
        discounted = subtotal - discount
        tax = Money(round(discounted.cents * float(tax_rate(region))))
        tot = discounted + tax
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot)
    if discount is not None:
        order.meta["promo_code"] = code.strip().upper()
        order.meta["discount"] = discount.plain()
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
