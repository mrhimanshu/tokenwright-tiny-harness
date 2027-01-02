"""Refunds for support: all or part of an order."""
from . import events
from .errors import ValidationError
from .money import Money, total


def refund(store, order_id, items=None):
    """Refund items {sku: qty}, or everything not yet refunded if items is None.

    Returns the Money to give back, tax included. Refunded units go back into stock.

    The amount is the refunded goods' share of order.total (what was charged), worked out
    on the running total so that partial refunds always add up to exactly order.total.
    """
    order = store.get_order(order_id)
    if order.status not in ("placed", "partially_refunded"):
        raise ValidationError(f"order {order_id!r} is {order.status}, it can't be refunded")

    ordered, prices = {}, {}
    for li in order.items:
        ordered[li.sku] = ordered.get(li.sku, 0) + li.qty
        prices[li.sku] = li.unit_price
    done = order.meta.get("refunded_qty", {})
    left = {sku: qty - done.get(sku, 0) for sku, qty in ordered.items()}

    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty > 0}
    if not items:
        raise ValidationError("nothing to refund")
    # Check every line before changing anything.
    for sku, qty in items.items():
        if sku not in ordered:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left[sku]:
            raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    refunded_qty = {sku: done.get(sku, 0) + items.get(sku, 0) for sku in ordered}
    before = order.meta.get("refunded", Money.zero())
    if refunded_qty == ordered:
        after, status = order.total, "refunded"
    else:
        goods = total(prices[sku] * qty for sku, qty in refunded_qty.items())
        # order.total * goods / order.subtotal, rounded half-up in integer cents
        base = order.subtotal.cents
        after = Money((2 * order.total.cents * goods.cents + base) // (2 * base)) if base else Money.zero()
        status = "partially_refunded"
    amount = after - before

    order.meta["refunded_qty"] = refunded_qty
    order.meta["refunded"] = after
    order.status = status
    store.save_order(order)
    for sku, qty in items.items():
        store.restock(sku, qty)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        amount=amount.plain(),
        items=dict(items),
        status=status,
    )
    return amount
