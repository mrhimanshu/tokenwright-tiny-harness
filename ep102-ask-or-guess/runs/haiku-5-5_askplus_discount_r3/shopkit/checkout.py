from datetime import date, datetime, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config, events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .money import Money
from .pricing import compute_totals


def _resolve_promo(store, code, customer_id, now, gross):
    """Return (normalized_code, discount Money) for a promo code, or (None, zero) if no code.

    Raises ValidationError for unknown, expired, or not-eligible codes.
    """
    if code is None:
        return None, Money.zero()
    key = code.strip().upper()
    spec = config.DISCOUNTS.get(key)
    if spec is None:
        raise ValidationError("unknown promo code")
    order_day = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if order_day > date.fromisoformat(spec["expires"]):
        raise ValidationError("promo code has expired")
    if spec.get("first_order_only") and store.customer_has_orders(customer_id):
        raise ValidationError("promo code is only valid on a first order")
    if spec["kind"] == "percent":
        discount = gross.times_rate(Decimal(spec["value"]) / Decimal(100))
    elif spec["kind"] == "fixed":
        discount = Money.from_str(spec["value"])
    else:
        raise ValueError(f"bad discount kind for {key!r}")
    return key, min(discount, gross)  # a discount never exceeds the merchandise


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    code is an optional promo code (see config.DISCOUNTS). Unknown, expired, or
    ineligible codes raise ValidationError before any stock is taken.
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
    gross = sum((li.amount for li in items), Money.zero())
    promo, discount = _resolve_promo(store, code, customer_id, now, gross)
    subtotal, tax, tot = compute_totals(items, region, discount)
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot)
    if promo:
        order.meta["promo_code"] = promo
        order.meta["discount"] = discount
    store.save_order(order)
    events.emit(
        "order.placed",
        order_id=order.id,
        customer_id=customer_id,
        total=tot.plain(),
        promo_code=promo,
        discount=discount.plain(),
    )
    return order
