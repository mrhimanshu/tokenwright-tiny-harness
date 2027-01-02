"""Refunds for support.

This records the refund and announces it. It does not call a payment provider
or put goods back into stock (a refund doesn't mean sellable goods came back).
"""
from . import events
from .errors import ValidationError
from .money import Money, total


def refund(store, order_id, items=None):
    """Refund an order and return the amount (Money, tax included).

    items is {sku: qty}; None refunds everything not yet refunded.

    Amounts come from what the order was charged, not current prices or tax
    rates. Tax is shared in proportion to the value refunded, so a series of
    partial refunds adds up to exactly order.total.
    """
    order = store.get_order(order_id)
    if order.status not in ("placed", "partially_refunded"):
        raise ValidationError(f"order {order_id!r} is {order.status}, it can't be refunded")

    lines = {li.sku: li for li in order.items}
    done = order.meta.get("refunded", {})
    left = {sku: li.qty - done.get(sku, 0) for sku, li in lines.items()}

    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty}
    elif not items:
        raise ValidationError("nothing to refund")
    for sku, qty in items.items():
        if sku not in lines:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left[sku]:
            raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")

    now_done = {sku: done.get(sku, 0) + items.get(sku, 0) for sku in lines}
    before = total(lines[sku].unit_price * qty for sku, qty in done.items())
    after = total(lines[sku].unit_price * qty for sku, qty in now_done.items())
    amount = after - before + _tax_share(order, after) - _tax_share(order, before)

    order.meta["refunded"] = now_done
    complete = all(now_done[sku] == li.qty for sku, li in lines.items())
    order.status = "refunded" if complete else "partially_refunded"
    store.save_order(order)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        amount=amount.plain(),
        items=dict(items),
        status=order.status,
    )
    return amount


def _tax_share(order, refunded_subtotal):
    """Part of order.tax belonging to refunded_subtotal, rounded half-up."""
    sub = order.subtotal.cents
    if not sub:
        return Money.zero()
    return Money((2 * order.tax.cents * refunded_subtotal.cents + sub) // (2 * sub))
