from datetime import datetime, timezone

from . import events
from .discounts import compute_discount, normalize_code
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .money import Money
from .pricing import compute_totals, tax_rate


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    code is an optional promo code. It comes off before tax; an unknown or expired
    code raises ValidationError and no order is placed.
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
    code = normalize_code(code)
    discount = Money.zero()
    if code is not None:
        discount = compute_discount(code, subtotal, now)
        # Tax the discounted subtotal, rounded once, exactly as the receipt does.
        taxable = subtotal - discount
        tax = taxable.times_rate(tax_rate(region))
        tot = taxable + tax
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(
        store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot,
        discount=discount, discount_code=code,
    )
    store.save_order(order)
    events.emit(
        "order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain(),
        discount=discount.plain(), discount_code=code,
    )
    return order
