"""Refunds: full or partial (by sku/qty) refunds of placed orders. Called by support tooling."""
from decimal import Decimal

from . import config, events
from .errors import ValidationError
from .money import Money


def refund(store, order_id, items=None):
    """Refund an order, returning the Money amount refunded by this call.

    items: None refunds everything still outstanding on the order; otherwise a
    {sku: qty} mapping of what to return (same shape as a cart). Returned units
    go back into stock. Nothing is changed unless the whole request is valid.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    meta = order.meta
    refunded_qty = dict(meta.get("refunded_qty", {}))
    refunded_cents = int(meta.get("refunded_cents", 0))

    ordered_qty = {}
    unit_price = {}
    for li in order.items:
        ordered_qty[li.sku] = ordered_qty.get(li.sku, 0) + li.qty
        unit_price[li.sku] = li.unit_price

    if items is None:
        request = {sku: ordered_qty[sku] - refunded_qty.get(sku, 0) for sku in ordered_qty}
        request = {sku: q for sku, q in request.items() if q > 0}
        if not request:
            raise ValidationError(f"order {order_id!r} has already been fully refunded")
    else:
        if not items:
            raise ValidationError("nothing to refund")
        request = {}
        for sku, qty in items.items():
            if sku not in ordered_qty:
                raise ValidationError(f"{sku!r} is not on order {order_id!r}")
            if not isinstance(qty, int) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            if qty > ordered_qty[sku] - refunded_qty.get(sku, 0):
                raise ValidationError(f"only {ordered_qty[sku] - refunded_qty.get(sku, 0)} of {sku!r} left to refund")
            request[sku] = qty

    # Amount: a line's refund is its unit price times qty plus tax at the order's
    # region rate. A full refund takes whatever is left of order.total, so
    # rounding never leaves a cent behind.
    after = {sku: refunded_qty.get(sku, 0) + request.get(sku, 0) for sku in ordered_qty}
    all_back = all(after[sku] == ordered_qty[sku] for sku in ordered_qty)
    if all_back:
        amount_cents = order.total.cents - refunded_cents
    else:
        rate = Decimal(config.TAX_RATES[order.region])
        amount_cents = 0
        for sku, qty in request.items():
            line = unit_price[sku] * qty
            amount_cents += line.cents + round(line.cents * float(rate))
    amount = Money(amount_cents)

    for sku, qty in request.items():
        store.restock(sku, qty)
        refunded_qty[sku] = refunded_qty.get(sku, 0) + qty

    meta["refunded_qty"] = refunded_qty
    meta["refunded_cents"] = refunded_cents + amount_cents
    order.status = "refunded" if all_back else "partially_refunded"
    store.save_order(order)

    events.emit(
        "order.refunded",
        order_id=order_id,
        amount=amount.plain(),
        items=dict(request),
        status=order.status,
    )
    return amount
