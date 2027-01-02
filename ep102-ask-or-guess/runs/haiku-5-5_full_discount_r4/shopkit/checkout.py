from datetime import date, datetime, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config, events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .money import Money, total
from .pricing import compute_totals


def _resolve_discount(store, customer_id, code, subtotal, now):
    """Return (discount Money, normalised code) for a promo code. Raises ValidationError.

    Read-only: nothing is changed on the store, so a failure here leaves the cart alone.
    """
    wanted = code.strip().upper()
    codes = {k.strip().upper(): v for k, v in config.DISCOUNTS.items()}
    rule = codes.get(wanted)
    if rule is None:
        raise ValidationError(f"unknown promo code {code!r}")

    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(rule["expires"]):
        raise ValidationError(f"promo code {wanted} expired")

    if wanted == "WELCOME15" and any(o.customer_id == customer_id for o in store.orders.values()):
        raise ValidationError("WELCOME15 is for first orders only")

    value = Decimal(rule["value"])
    if rule["kind"] == "percent":
        discount = subtotal.times_rate(value / 100)
    elif rule["kind"] == "fixed":
        discount = Money.from_str(value)
    else:
        raise ValidationError(f"promo code {wanted} is misconfigured")
    return discount, wanted


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    code is an optional promo code from config.DISCOUNTS.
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

    meta = {}
    discount = None
    if code is not None:
        subtotal_before = total(i.amount for i in items)
        discount, wanted = _resolve_discount(store, customer_id, code, subtotal_before, now)
        meta = {
            "promo_code": wanted,
            "discount": discount.plain(),
            "subtotal_before_discount": subtotal_before.plain(),
        }

    subtotal, tax, tot = compute_totals(items, region, discount=discount)
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot, meta=meta)
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
