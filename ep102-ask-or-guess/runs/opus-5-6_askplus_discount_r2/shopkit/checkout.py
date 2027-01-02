from datetime import datetime, timezone

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .money import Money
from .pricing import compute_totals, tax_rate
from .promos import discount_for, validate_code


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    code is an optional promo code; one that can't be used raises ValidationError.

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
    discount = Money.zero()
    promo_fields = {}
    if code is not None:
        code = validate_code(store, customer_id, code, now)
        discount = discount_for(code, subtotal)
        # Tax the discounted subtotal, rounded once, so the charge matches the receipt.
        tax = (subtotal - discount).times_rate(tax_rate(region))
        tot = subtotal - discount + tax
        promo_fields = {"promo_code": code, "discount": discount.plain()}
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot,
                  promo_code=code, discount=discount)
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain(), **promo_fields)
    return order
