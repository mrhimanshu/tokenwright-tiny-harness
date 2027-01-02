"""Order refunds. Called by support; refunds go back into stock."""
from . import events
from .errors import ValidationError
from .money import Money, total
from .pricing import tax_rate

PARTIAL = "partially_refunded"
FULL = "refunded"


def _refunded_qty(order):
    return order.meta.setdefault("refunded_qty", {})


def refund(store, order_id, items=None):
    """Refund part or all of an order.

    items is {sku: qty} for a partial refund. None refunds every remaining unit.
    Returns the Money refunded (goods plus tax on those goods).
    Validates everything before changing anything.
    """
    order = store.get_order(order_id)
    refunded = _refunded_qty(order)
    lines = {li.sku: li for li in order.items}

    if items is None:
        requested = {li.sku: li.qty - refunded.get(li.sku, 0) for li in order.items}
    else:
        if not isinstance(items, dict) or not items:
            raise ValidationError("items must be a non-empty {sku: qty} mapping")
        requested = {}
        for sku, qty in items.items():
            if sku not in lines:
                raise ValidationError(f"{sku!r} is not on order {order_id!r}")
            if not isinstance(qty, int) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            remaining = lines[sku].qty - refunded.get(sku, 0)
            if qty > remaining:
                raise ValidationError(
                    f"can only refund {remaining} of {sku!r} on order {order_id!r}"
                )
            requested[sku] = qty

    requested = {sku: q for sku, q in requested.items() if q > 0}
    if not requested:
        raise ValidationError(f"order {order_id!r} has nothing left to refund")

    rate = tax_rate(order.region)
    goods = total(lines[sku].unit_price * qty for sku, qty in requested.items())
    tax = goods.times_rate(rate)
    amount = goods + tax

    for sku, qty in requested.items():
        refunded[sku] = refunded.get(sku, 0) + qty
        store.restock(sku, qty)

    fully = all(refunded.get(li.sku, 0) >= li.qty for li in order.items)
    order.status = FULL if fully else PARTIAL
    store.save_order(order)
    events.emit(
        "order.refunded",
        order_id=order.id,
        items={sku: qty for sku, qty in requested.items()},
        amount=amount.plain(),
        status=order.status,
    )
    return amount
