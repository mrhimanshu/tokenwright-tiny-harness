"""Refunds: return some or all of an order's units to stock and record the money back."""
from . import events
from .errors import ValidationError
from .money import total
from .pricing import tax_rate

REFUNDED_QTY_KEY = "refunded_qty"


def refund(store, order_id, items=None):
    """Refund an order (or part of it).

    items: {sku: qty} for partial refunds, or None to refund everything not yet refunded.
    Returns the refund amount as Money (goods + tax, tax rounded half-up per line).
    Validates everything before changing any state.
    """
    order = store.get_order(order_id)
    refunded = order.meta.setdefault(REFUNDED_QTY_KEY, {})
    lines = {li.sku: li for li in order.items}

    if items is None:
        requested = {
            li.sku: li.qty - refunded.get(li.sku, 0)
            for li in order.items
            if li.qty - refunded.get(li.sku, 0) > 0
        }
        if not requested:
            raise ValidationError(f"order {order_id!r} has nothing left to refund")
    else:
        if not items:
            raise ValidationError("refund needs at least one item")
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

    rate = tax_rate(order.region)
    line_amounts = []
    for sku, qty in requested.items():
        goods = lines[sku].unit_price * qty
        tax = goods.times_rate(rate)
        line_amounts.append(goods + tax)
    amount = total(line_amounts)

    # All checks passed; apply the changes.
    for sku, qty in requested.items():
        refunded[sku] = refunded.get(sku, 0) + qty
        store.restock(sku, qty)

    fully_refunded = all(refunded.get(li.sku, 0) >= li.qty for li in order.items)
    order.status = "refunded" if fully_refunded else "partially_refunded"
    store.save_order(order)

    events.emit(
        "order.refunded",
        order_id=order_id,
        items=dict(requested),
        amount=amount.plain(),
        status=order.status,
    )
    return amount
