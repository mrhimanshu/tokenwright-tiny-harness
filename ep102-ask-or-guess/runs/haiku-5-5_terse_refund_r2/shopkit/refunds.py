"""Refunds: full or partial. Returned goods go back into stock; refund state is kept on order.meta."""
from . import events
from .errors import ValidationError
from .money import Money

REFUNDABLE = ("placed", "partially_refunded")


def _ordered_qty(order):
    qty = {}
    unit = {}
    for li in order.items:
        qty[li.sku] = qty.get(li.sku, 0) + li.qty
        unit.setdefault(li.sku, li.unit_price)
    return qty, unit


def _tax_through(order, refunded_subtotal_cents):
    """Cumulative tax refunded once `refunded_subtotal_cents` of the subtotal has been refunded.

    Allocated proportionally to the order's own stored tax, so it doesn't depend on current
    tax config and a full refund returns exactly order.tax. Rounds half-up, in integers.
    """
    sub = order.subtotal.cents
    if sub == 0:
        return order.tax.cents if refunded_subtotal_cents >= sub else 0
    return (order.tax.cents * refunded_subtotal_cents * 2 + sub) // (2 * sub)


def refund(store, order_id, items=None):
    """Refund an order, or part of it.

    items: None to refund everything not yet refunded, or {sku: qty} for a partial refund.
    Returns the Money amount refunded (subtotal + proportional tax).
    """
    order = store.get_order(order_id)
    if order.status not in REFUNDABLE:
        raise ValidationError(f"order {order_id!r} is {order.status}, can't refund it")

    ordered, unit = _ordered_qty(order)
    done = dict(order.meta.get("refunded_qty", {}))
    remaining = {sku: q - done.get(sku, 0) for sku, q in ordered.items()}

    if items is None:
        request = {sku: q for sku, q in remaining.items() if q > 0}
        if not request:
            raise ValidationError(f"order {order_id!r} has nothing left to refund")
    else:
        if not isinstance(items, dict) or not items:
            raise ValidationError("items must be a non-empty {sku: qty} mapping")
        request = {}
        for sku, qty in items.items():
            if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            if sku not in ordered:
                raise ValidationError(f"{sku!r} isn't on order {order_id!r}")
            if qty > remaining[sku]:
                raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")
            request[sku] = qty

    old_sub = sum(unit[s].cents * done.get(s, 0) for s in ordered)
    delta_sub = sum(unit[s].cents * q for s, q in request.items())
    delta_tax = _tax_through(order, old_sub + delta_sub) - _tax_through(order, old_sub)
    amount = Money(delta_sub + delta_tax)

    for sku, qty in request.items():
        store.restock(sku, qty)

    new_done = dict(done)
    for sku, qty in request.items():
        new_done[sku] = new_done.get(sku, 0) + qty
    order.meta["refunded_qty"] = new_done
    fully = all(new_done.get(s, 0) >= q for s, q in ordered.items())
    order.status = "refunded" if fully else "partially_refunded"
    store.save_order(order)

    events.emit(
        "order.refunded",
        order_id=order.id,
        amount=amount.plain(),
        items=dict(request),
        status=order.status,
    )
    return amount
