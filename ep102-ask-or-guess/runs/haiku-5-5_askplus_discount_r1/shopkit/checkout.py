from datetime import datetime, timezone

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .money import Money
from .pricing import compute_totals, tax_rate
from .promos import discount_for


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    code is an optional promo code. The discount comes off the subtotal before tax,
    and Order.subtotal holds the discounted amount.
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
    meta = {}
    if code is not None:
        # Validate the code before any stock is taken.
        discount, applied = discount_for(code, customer_id, store, subtotal, now)
        subtotal = subtotal - discount
        tax = subtotal.times_rate(tax_rate(region))
        tot = subtotal + tax
        meta = {"promo_code": applied, "discount": discount.plain()}
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot, meta=meta)
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
