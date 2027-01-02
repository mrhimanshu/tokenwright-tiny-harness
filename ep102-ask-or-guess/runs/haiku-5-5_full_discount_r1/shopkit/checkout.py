from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from . import config, events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .money import Money, total
from .pricing import compute_totals, discount_amount, find_promo


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    code is an optional promo code from config.DISCOUNTS.
    """
    if not cart:
        raise ValidationError("cart is empty")
    now = now or datetime.now(timezone.utc)

    promo = None
    if code is not None:
        order_date = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
        key, spec = find_promo(code, order_date)
        if spec.get("first_order_only") and any(
            o.customer_id == customer_id for o in store.orders.values()
        ):
            raise ValidationError(f"promo code {key!r} is for first orders only")
        promo = (key, spec)

    items = []
    for sku, qty in cart.items():
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        p = store.get_product(sku)
        if p.stock < qty:
            raise OutOfStock(f"only {p.stock} of {sku!r} left")
        items.append(LineItem(sku, qty, p.price))

    discount = Money.zero()
    meta = {}
    if promo is not None:
        key, spec = promo
        discount = discount_amount(spec, total(li.amount for li in items))
        meta = {"promo_code": key, "discount": discount}

    subtotal, tax, tot = compute_totals(items, region, discount)
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot, meta=meta)
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
