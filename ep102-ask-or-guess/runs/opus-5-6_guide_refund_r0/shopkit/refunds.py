from . import events
from .errors import ValidationError
from .money import Money, total


def refund(store, order_id, items=None):
    """Refund an order and return the Money given back, tax included.

    items is {sku: qty} for a partial refund; None refunds everything not yet refunded.
    Refunded units go back into stock. What has been refunded so far is kept in
    order.meta["refunded_items"] ({sku: qty}) and order.meta["refunded_total"] (Money).
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    done = order.meta.get("refunded_items", {})
    remaining = {li.sku: li.qty - done.get(li.sku, 0) for li in order.items}
    if not any(remaining.values()):
        raise ValidationError(f"order {order_id!r} is already fully refunded")

    if items is None:
        items = {sku: qty for sku, qty in remaining.items() if qty}
    if not items:
        raise ValidationError("no items to refund")
    # Validate everything before changing anything.
    for sku, qty in items.items():
        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if sku not in remaining:
            raise ValidationError(f"{sku!r} is not in order {order_id!r}")
        if qty > remaining[sku]:
            raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    refunded_items = dict(done)
    for sku, qty in items.items():
        refunded_items[sku] = refunded_items.get(sku, 0) + qty
    refunded_total = _paid_for(order, refunded_items)
    amount = refunded_total - order.meta.get("refunded_total", Money.zero())

    fully = all(refunded_items.get(li.sku, 0) == li.qty for li in order.items)
    order.meta["refunded_items"] = refunded_items
    order.meta["refunded_total"] = refunded_total
    order.status = "refunded" if fully else "partially_refunded"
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
    """Share of order.total paid for these quantities, rounded half-up to the cent.

    Works from the stored total, not today's tax rates. Callers pass cumulative
    quantities, so a series of partial refunds adds up to exactly order.total.
    """
    if order.subtotal == Money.zero():
        return order.total
    part = total(li.unit_price * quantities.get(li.sku, 0) for li in order.items)
    whole = order.subtotal.cents
    return Money((2 * order.total.cents * part.cents + whole) // (2 * whole))
