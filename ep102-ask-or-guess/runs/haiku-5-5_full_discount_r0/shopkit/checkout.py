from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from . import config, events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .money import total
from .pricing import compute_totals, discount_amount

FIRST_ORDER_ONLY_CODES = {"WELCOME15"}


def _resolve_code(store, customer_id, code, order_date, subtotal):
    """Validate a promo code. Returns (normalised code, discount Money). Raises ValidationError."""
    if not isinstance(code, str):
        raise ValidationError("promo code must be a string")
    wanted = code.strip().upper()
    spec = None
    for name, s in config.DISCOUNTS.items():  # read at call time
        if name.strip().upper() == wanted:
            spec = s
            break
    if spec is None:
        raise ValidationError(f"unknown promo code {code!r}")
    if order_date > date.fromisoformat(spec["expires"]):
        raise ValidationError(f"promo code {wanted} has expired")
    if wanted in FIRST_ORDER_ONLY_CODES and any(
        o.customer_id == customer_id for o in store.orders.values()
    ):
        raise ValidationError(f"promo code {wanted} is for first orders only")
    return wanted, discount_amount(subtotal, spec)


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    code is an optional promo code from config.DISCOUNTS; it comes off the subtotal before tax.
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
        subtotal_pre = total(li.amount for li in items)
        order_date = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
        wanted, discount = _resolve_code(store, customer_id, code, order_date, subtotal_pre)
        meta = {"promo_code": wanted, "discount": discount.plain()}
    subtotal, tax, tot = compute_totals(items, region, discount)
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot, meta=meta)
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
