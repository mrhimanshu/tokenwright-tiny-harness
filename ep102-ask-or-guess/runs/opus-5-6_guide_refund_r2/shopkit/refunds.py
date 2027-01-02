"""Full and partial refunds."""
from . import events
from .errors import ValidationError
from .money import Money, total


def refund(store, order_id, items=None):
    """Refund an order and return the Money given back, tax included.

    items is {sku: qty}; None refunds everything not refunded yet. Refunded units
    go back into stock. Quantities refunded so far are kept in order.meta["refunded"].
    """
    order = store.get_order(order_id)
    if order.status in ("refunded", "cancelled"):
        raise ValidationError(f"order {order_id!r} is already {order.status}")

    before = order.meta.get("refunded", {})
    remaining = {li.sku: li.qty - before.get(li.sku, 0) for li in order.items}
    if items is None:
        items = {sku: qty for sku, qty in remaining.items() if qty > 0}
    elif not items:
        raise ValidationError("no items to refund")

    # Check everything before changing anything.
    for sku, qty in items.items():
        if sku not in remaining:
            raise ValidationError(f"{sku!r} is not in order {order_id!r}")
        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > remaining[sku]:
            raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    after = dict(before)
    for sku, qty in items.items():
        after[sku] = after.get(sku, 0) + qty
    amount = _paid_for(order, after) - _paid_for(order, before)

    order.meta["refunded"] = after
    fully_refunded = all(after.get(li.sku, 0) == li.qty for li in order.items)
    order.status = "refunded" if fully_refunded else "partially_refunded"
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
    """What the customer paid for these quantities, with their share of order.tax.

    Uses the tax actually charged, not today's rate. refund() takes the difference of
    two cumulative amounts, so partial refunds always add up to exactly order.total.
    """
    subtotal = total(li.unit_price * quantities.get(li.sku, 0) for li in order.items)
    if not order.subtotal.cents:
        return subtotal
    # order.tax * subtotal / order.subtotal, rounded half-up in integer cents
    whole = order.subtotal.cents
    tax = (2 * order.tax.cents * subtotal.cents + whole) // (2 * whole)
    return subtotal + Money(tax)
