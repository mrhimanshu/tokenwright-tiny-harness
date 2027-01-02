from datetime import datetime, timezone

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from datetime import date
from decimal import Decimal

from . import config
from .money import Money
from .pricing import compute_totals, tax_rate


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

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
    subtotal, tax, tot = compute_totals(items, region)
    if code is not None:
        off = _discount(code, subtotal, now)
        if code.strip().upper() == "WELCOME15" and any(o.customer_id == customer_id for o in store.orders.values()):
            raise ValidationError("WELCOME15 is for first orders only")
        base = max(subtotal - off, Money.zero())
        tax = base.times_rate(tax_rate(region))
        tot = base + tax
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot)
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order


def _discount(code, subtotal, now):
    key = code.strip().upper()
    spec = config.DISCOUNTS.get(key)
    if spec is None:
        raise ValidationError(f"unknown code {code!r}")
    if now.date() > date.fromisoformat(spec["expires"]):
        raise ValidationError(f"code {key} expired")
    if spec["kind"] == "percent":
        return subtotal.times_rate(Decimal(spec["value"]) / 100)
    return Money.from_str(spec["value"])
