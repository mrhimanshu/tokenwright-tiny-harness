from datetime import datetime, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config, events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .money import Money, total
from .pricing import compute_totals


def _resolve_discount(store, customer_id, code, subtotal, now):
    """Return the Money amount a promo code takes off `subtotal`. Raises ValidationError."""
    wanted = code.strip().upper()
    match = {k.strip().upper(): v for k, v in config.DISCOUNTS.items()}
    rule = match.get(wanted)
    if rule is None:
        raise ValidationError(f"unknown promo code {code!r}")

    # Expiry is judged on the shop's business day, not UTC.
    order_day = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if order_day > datetime.fromisoformat(rule["expires"]).date():
        raise ValidationError(f"promo code {wanted!r} has expired")

    if wanted == "WELCOME15" and store.has_orders(customer_id):
        raise ValidationError(f"promo code {wanted!r} is for first orders only")

    if rule["kind"] == "percent":
        discount = subtotal.times_rate(Decimal(str(rule["value"])) / 100)
    elif rule["kind"] == "fixed":
        discount = Money.from_str(rule["value"])
    else:
        raise ValidationError(f"promo code {wanted!r} is misconfigured")

    # Never discount below zero.
    return Money(min(discount.cents, subtotal.cents))


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    code is an optional promo code from config.DISCOUNTS.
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
        full_subtotal = total(i.amount for i in items)
        discount = _resolve_discount(store, customer_id, code, full_subtotal, now)
    subtotal, tax, tot = compute_totals(items, region, discount)
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    meta = {}
    if discount is not None:
        meta = {"promo_code": code.strip().upper(), "discount": discount.plain()}
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot, meta=meta)
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
