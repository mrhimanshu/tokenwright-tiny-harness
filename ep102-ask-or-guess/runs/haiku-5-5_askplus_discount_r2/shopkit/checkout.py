from datetime import datetime, timezone, date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config, events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .money import Money, total
from .pricing import compute_totals


def _resolve_promo(code, now):
    """Return (normalized_code, spec) for a valid promo code, else raise ValidationError."""
    if not isinstance(code, str):
        raise ValidationError("promo code must be a string")
    key = code.strip().upper()
    specs = {k.upper(): v for k, v in config.DISCOUNTS.items()}
    spec = specs.get(key)
    if spec is None:
        raise ValidationError(f"unknown promo code {code!r}")
    # Expiry is an inclusive calendar date on the shop's clock.
    shop_day = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if shop_day > date.fromisoformat(spec["expires"]):
        raise ValidationError(f"promo code {key!r} has expired")
    return key, spec


def _discount_for(spec, subtotal):
    """Discount amount for a promo spec, capped so the order can't go negative."""
    if spec["kind"] == "percent":
        d = subtotal.times_rate(Decimal(spec["value"]) / 100)
    elif spec["kind"] == "fixed":
        d = Money.from_str(spec["value"])
    else:
        raise RuntimeError(f"unknown discount kind {spec['kind']!r}")
    return min(d, subtotal)


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    code is an optional promo code (case-insensitive). Invalid or expired codes raise
    ValidationError before any stock is reserved.
    """
    if not cart:
        raise ValidationError("cart is empty")
    now = now or datetime.now(timezone.utc)
    promo = _resolve_promo(code, now) if code is not None else None
    items = []
    for sku, qty in cart.items():
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        p = store.get_product(sku)
        if p.stock < qty:
            raise OutOfStock(f"only {p.stock} of {sku!r} left")
        items.append(LineItem(sku, qty, p.price))
    discount = Money.zero()
    if promo is not None:
        discount = _discount_for(promo[1], total(li.amount for li in items))
    subtotal, tax, tot = compute_totals(items, region, discount)
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    meta = {}
    if promo is not None:
        meta = {"promo_code": promo[0], "discount": discount}
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot,
                  meta=meta)
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
