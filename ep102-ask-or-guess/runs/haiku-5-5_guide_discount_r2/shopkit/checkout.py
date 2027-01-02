from datetime import datetime, timezone

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .money import Money
from .pricing import compute_totals
from .promos import discount_for


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    code is an optional promo code; unknown or expired codes raise ValidationError.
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
    subtotal = sum((li.amount for li in items), Money.zero())
    promo_code, discount = None, Money.zero()
    if code is not None and code.strip():
        # Validate before any stock is taken, so a bad code leaves no side effects.
        promo_code, discount = discount_for(code, subtotal, now)
    subtotal, tax, tot = compute_totals(items, region, discount)
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    meta = {"promo_code": promo_code} if promo_code else {}
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot,
                  discount=discount, meta=meta)
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
