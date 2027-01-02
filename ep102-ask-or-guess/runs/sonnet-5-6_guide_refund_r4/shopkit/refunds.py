"""Refunds, full or partial, for support."""
from . import events
from .errors import ValidationError
from .money import Money


def refund(store, order_id, items=None):
    """Refund items {sku: qty} of an order, or everything not yet refunded if items is None.

    Returns the Money to give back, tax included. The refunded units go back into stock.
    This records the refund but does not move money itself.
    """
    order = store.get_order(order_id)
    if order.status not in ("placed", "partially_refunded"):
        raise ValidationError(f"cannot refund a {order.status} order")

    ordered = {li.sku: li for li in order.items}
    done = order.meta.get("refunded_items", {})
    left = {sku: li.qty - done.get(sku, 0) for sku, li in ordered.items()}

    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty}
    if not items:
        raise ValidationError("nothing to refund")
    # Check every line before changing anything, so a bad request has no effect.
    for sku, qty in items.items():
        if sku not in ordered:
            raise ValidationError(f"{sku!r} is not on order {order_id}")
        if type(qty) is not int or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left[sku]:
            raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    refunded = {sku: done.get(sku, 0) + items.get(sku, 0) for sku in ordered}
    before = order.meta.get("refunded_total", Money.zero())
    # Share of what was actually charged, worked out on the running total so that
    # rounding never drifts: refunding everything returns exactly order.total.
    goods = sum(ordered[sku].unit_price.cents * qty for sku, qty in refunded.items())
    paid, subtotal = order.total.cents, order.subtotal.cents
    after = Money((2 * paid * goods + subtotal) // (2 * subtotal) if subtotal else 0)
    amount = after - before

    for sku, qty in items.items():
        store.restock(sku, qty)
    order.meta["refunded_items"] = refunded
    order.meta["refunded_total"] = after
    complete = all(refunded[sku] == li.qty for sku, li in ordered.items())
    order.status = "refunded" if complete else "partially_refunded"
    store.save_order(order)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        items=dict(items),
        amount=amount.plain(),
        refunded_total=after.plain(),
        status=order.status,
    )
    return amount
