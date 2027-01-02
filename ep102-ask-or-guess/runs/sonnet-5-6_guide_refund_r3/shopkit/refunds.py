"""Refunds for support."""
from . import events
from .errors import ValidationError
from .money import Money


def refund(store, order_id, items=None):
    """Refund all or part of an order and return the Money to give back, tax included.

    items is {sku: qty}; None means everything not yet refunded. Refunded units go
    back into stock. This records the refund; it does not call the payment provider.
    """
    order = store.get_order(order_id)
    if order.status not in ("placed", "partially_refunded"):
        raise ValidationError(f"order {order_id} is {order.status}, cannot refund")

    bought, prices = {}, {}
    for li in order.items:
        bought[li.sku] = bought.get(li.sku, 0) + li.qty
        prices[li.sku] = li.unit_price
    done = order.meta.get("refunded_items", {})
    left = {sku: qty - done.get(sku, 0) for sku, qty in bought.items()}

    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty}
    if not items:
        raise ValidationError("nothing to refund")
    # Check every line before changing anything, so a bad request has no effect.
    for sku, qty in items.items():
        if sku not in bought:
            raise ValidationError(f"{sku!r} is not on order {order_id}")
        if type(qty) is not int or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left[sku]:
            raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    refunded = {sku: done.get(sku, 0) + items.get(sku, 0) for sku in bought}
    full = refunded == bought

    # Share out what was actually charged (order.total) rather than recomputing tax.
    # Working from the running total means partial refunds never drift: once every
    # unit is refunded, the amounts add up to order.total to the cent.
    before = order.meta.get("refunded_cents", 0)
    if full:
        after = order.total.cents
    else:
        goods = sum(prices[sku].cents * qty for sku, qty in refunded.items())
        subtotal = order.subtotal.cents
        after = (2 * order.total.cents * goods + subtotal) // (2 * subtotal) if subtotal else 0
    amount = Money(after - before)

    order.meta["refunded_items"] = refunded
    order.meta["refunded_cents"] = after
    order.status = "refunded" if full else "partially_refunded"
    store.save_order(order)
    for sku, qty in items.items():
        store.restock(sku, qty)  # emits stock.restocked
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        amount=amount.plain(),
        items=dict(items),
        status=order.status,
    )
    return amount
