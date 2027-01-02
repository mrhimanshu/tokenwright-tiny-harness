from datetime import datetime, timezone

from . import events
from .errors import OutOfStock, ValidationError
from .models import LineItem, Order
from .money import Money
from .pricing import compute_totals, tax_rate
from .promos import discount_amount, find_promo


def place_order(store, customer_id, cart, region, now=None, idempotency_key=None, code=None):
    """Create an order from cart {sku: qty}. Called by POST /orders.

    code is an optional promo code from config.DISCOUNTS. order.subtotal stays the
    pre-discount amount; order.discount comes off it before tax.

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
    if code is not None:
        code, promo = find_promo(store, customer_id, code, now)
        discount = discount_amount(promo, subtotal)
        discounted = subtotal - discount
        tax = discounted.times_rate(tax_rate(region))  # rounded once, same as the receipt
        tot = discounted + tax
    for li in items:
        store.get_product(li.sku).stock -= li.qty
    order = Order(
        store.next_order_id(), customer_id, items, region, now, subtotal, tax, tot,
        discount=discount, promo_code=code,
    )
    store.save_order(order)
    events.emit("order.placed", order_id=order.id, customer_id=customer_id, total=tot.plain())
    return order
