from datetime import datetime, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config, events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .money import Money, total
from .pricing import compute_totals, tax_rate


def _discount_for(code, gross, now):
    """Return the Money discount for promo `code` against `gross`, or raise ValidationError."""
    key = code.strip().upper()
    spec = config.DISCOUNTS.get(key)
    if spec is None:
        raise ValidationError(f"unknown promo code {code!r}")
    # Codes expire at the end of their stated day on the shop's business clock.
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > datetime.fromisoformat(spec["expires"]).date():
        raise ValidationError(f"promo code {key!r} has expired")
    value = Decimal(spec["value"])
    if spec["kind"] == "percent":
        amount = gross.times_rate(value / 100)
    elif spec["kind"] == "fixed":
        amount = Money.from_str(value)
    else:
        raise ValueError(f"bad discount kind for {key!r}: {spec['kind']!r}")
    # Never discount more than the goods are worth.
    return Money(min(amount.cents, gross.cents)), key


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    code is an optional promo code (see config.DISCOUNTS). subtotal on the order is
    the amount after the discount; the gross amount and discount are in order.meta.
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

    meta = {}
    if code is None:
        subtotal, tax, tot = compute_totals(items, region)
    else:
        gross = total(i.amount for i in items)
        discount, key = _discount_for(code, gross, now)
        subtotal = gross - discount
        tax = subtotal.times_rate(tax_rate(region))
        tot = subtotal + tax
        meta = {"promo_code": key, "gross_subtotal": gross, "discount": discount}

    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot, meta=meta)
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
