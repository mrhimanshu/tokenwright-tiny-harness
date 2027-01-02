"""Refunds: full or partial, per line item. Called by support tooling."""
from . import events
from .errors import ValidationError
from .money import Money
from .pricing import tax_rate

REFUNDABLE_STATUSES = ("placed", "partially_refunded")


def _tax_share(line_tax, refunded_qty, line_qty):
    """Tax owed back on `refunded_qty` of a line, rounded half-up to the cent.

    Computed on cumulative quantities so repeated partial refunds never drift
    by a cent and a full refund returns exactly the tax that was charged.
    """
    return (line_tax * refunded_qty * 2 + line_qty) // (2 * line_qty)


def refund(store, order_id, items=None):
    """Refund `items` ({sku: qty}) from an order, or everything still unrefunded if None.

    Restocks the refunded units, records them in order.meta["refunded_qty"],
    sets status to "partially_refunded" or "refunded", emits "order.refunded",
    and returns the Money amount refunded (goods plus their share of tax).
    """
    order = store.get_order(order_id)
    if order.status not in REFUNDABLE_STATUSES:
        raise ValidationError(f"order {order_id!r} is {order.status!r} and can't be refunded")

    refunded = order.meta.setdefault("refunded_qty", {})
    lines = {li.sku: li for li in order.items}

    if items is None:
        requested = {sku: li.qty - refunded.get(sku, 0) for sku, li in lines.items()}
        requested = {sku: qty for sku, qty in requested.items() if qty > 0}
    else:
        requested = {}
        for sku, qty in items.items():
            if sku not in lines:
                raise ValidationError(f"{sku!r} is not on order {order_id!r}")
            if not isinstance(qty, int) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            remaining = lines[sku].qty - refunded.get(sku, 0)
            if qty > remaining:
                raise ValidationError(f"only {remaining} of {sku!r} left to refund")
            requested[sku] = qty

    if not requested:
        raise ValidationError("nothing left to refund")

    # Mirror pricing.compute_totals so per-line tax matches what was charged.
    rate = float(tax_rate(order.region))
    amount = Money.zero()
    for sku, qty in requested.items():
        li = lines[sku]
        before = refunded.get(sku, 0)
        line_tax = round(li.amount.cents * rate)
        tax_back = _tax_share(line_tax, before + qty, li.qty) - _tax_share(line_tax, before, li.qty)
        amount = amount + li.unit_price * qty + Money(tax_back)

    # All validation passed; now apply.
    for sku, qty in requested.items():
        refunded[sku] = refunded.get(sku, 0) + qty
        store.restock(sku, qty)

    fully = all(refunded.get(sku, 0) == li.qty for sku, li in lines.items())
    order.status = "refunded" if fully else "partially_refunded"
    store.save_order(order)
    events.emit(
        "order.refunded",
        order_id=order.id,
        items=dict(requested),
        amount=amount.plain(),
        status=order.status,
    )
    return amount
