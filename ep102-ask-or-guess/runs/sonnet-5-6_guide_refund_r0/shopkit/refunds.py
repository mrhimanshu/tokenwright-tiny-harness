"""Full and partial refunds.

Amounts come from what was stored on the order at checkout, never from current
prices or tax rates.
"""
from . import events
from .errors import ValidationError
from .money import Money, total


def refund(store, order_id, items=None):
    """Refund items {sku: qty} of an order, or everything not yet refunded if items is None.

    Returns the Money to give back, tax included. Refunded units go back into stock.
    """
    order = store.get_order(order_id)
    if order.status not in ("placed", "partially_refunded"):
        raise ValidationError(f"order {order_id!r} is {order.status}, it can't be refunded")

    ordered = {li.sku: li.qty for li in order.items}
    done = order.meta.get("refunded_items", {})
    left = {sku: qty - done.get(sku, 0) for sku, qty in ordered.items()}

    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty}
    if not items:
        raise ValidationError("nothing to refund")

    # Check everything before changing anything, so a bad request has no effect.
    for sku, qty in items.items():
        if sku not in ordered:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if type(qty) is not int or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left[sku]:
            raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    now_done = {sku: done.get(sku, 0) + items.get(sku, 0) for sku in ordered}
    before = _paid_for(order, done)
    after = _paid_for(order, now_done)
    amount = after - before

    order.meta["refunded_items"] = {sku: qty for sku, qty in now_done.items() if qty}
    order.meta["refunded_amount"] = after
    order.status = "refunded" if now_done == ordered else "partially_refunded"
    store.save_order(order)

    for sku, qty in items.items():
        store.restock(sku, qty)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        amount=amount.plain(),
        items=dict(items),
        status=order.status,
    )
    return amount


def _paid_for(order, quantities):
    """What the customer paid for these units: their price plus their share of the tax.

    The share is rounded on the running total, so that any series of partial
    refunds adds up to exactly order.total.
    """
    subtotal = total(li.unit_price * quantities.get(li.sku, 0) for li in order.items)
    if not order.subtotal.cents:
        return subtotal
    # integer half-up of order.tax * subtotal / order.subtotal
    tax = (2 * order.tax.cents * subtotal.cents + order.subtotal.cents) // (2 * order.subtotal.cents)
    return subtotal + Money(tax)
