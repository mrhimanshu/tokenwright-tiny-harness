from datetime import datetime, timezone

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .money import Money
from .pricing import compute_totals, tax_rate
from .promo import discount_amount, validate_code


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    idempotency_key comes from the Idempotency-Key header the payment provider sends.
    code is an optional promo code; one that can't be used raises ValidationError.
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
    promo_data = {}
    if code is not None:
        code = validate_code(store, customer_id, code, now)
        discount = discount_amount(code, subtotal)
        # Tax the discounted subtotal, rounded once, so the charge matches the receipt.
        taxable = subtotal - discount
        tax = taxable.times_rate(tax_rate(region))
        tot = taxable + tax
        promo_data = {"promo_code": code, "discount": discount.plain()}
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(
        store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot,
        promo_code=code, discount=discount,
    )
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain(), **promo_data)
    return order
