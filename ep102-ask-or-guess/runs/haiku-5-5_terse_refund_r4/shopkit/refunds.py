"""Refunds: full or partial. Called by the support tooling.

items is {sku: qty} (same shape as a cart). items=None refunds everything
that is still refundable on the order.

Tax is refunded at the same rate the order was taxed at, computed per line
the same way checkout does it, so a full refund equals the order total.
"""
from . import events
from .errors import ValidationError
from .models import LineItem
from .pricing import compute_totals

REFUNDED_QTY = "refunded_qty"  # key in order.meta: {sku: qty already refunded}


def _refunded_so_far(order):
    return dict(order.meta.get(REFUNDED_QTY, {}))


def refund(store, order_id, items=None):
    """Refund part or all of an order. Returns the refunded (subtotal, tax, total) Money tuple."""
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    already = _refunded_so_far(order)
    lines = {li.sku: li for li in order.items}
    remaining = {li.sku: li.qty - already.get(li.sku, 0) for li in order.items}

    if items is None:
        to_refund = {sku: qty for sku, qty in remaining.items() if qty > 0}
        if not to_refund:
            raise ValidationError(f"order {order_id!r} has nothing left to refund")
    else:
        if not items:
            raise ValidationError("nothing to refund")
        to_refund = {}
        for sku, qty in items.items():
            if sku not in lines:
                raise ValidationError(f"{sku!r} is not on order {order_id!r}")
            if not isinstance(qty, int) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            if qty > remaining[sku]:
                raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")
            to_refund[sku] = qty

    refund_lines = [LineItem(sku, qty, lines[sku].unit_price) for sku, qty in to_refund.items()]
    subtotal, tax, total = compute_totals(refund_lines, order.region)

    for sku, qty in to_refund.items():
        already[sku] = already.get(sku, 0) + qty
    order.meta[REFUNDED_QTY] = already
    fully = all(li.qty - already.get(li.sku, 0) == 0 for li in order.items)
    order.status = "refunded" if fully else "partially_refunded"
    store.save_order(order)

    events.emit(
        "order.refunded",
        order_id=order.id,
        items=dict(to_refund),
        subtotal=subtotal.plain(),
        tax=tax.plain(),
        total=total.plain(),
        status=order.status,
    )
    return subtotal, tax, total
