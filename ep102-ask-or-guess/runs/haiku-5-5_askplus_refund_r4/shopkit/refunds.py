"""Refunds: full or partial, per line item. Returned units go back into stock.

Refund state lives in order.meta["refunded_qty"] as {sku: qty already refunded}.
No payment provider is called here; this only records the refund in shopkit.
"""
from . import events
from .errors import ValidationError
from .money import Money
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund `items` ({sku: qty}) from an order, or everything still unrefunded if items is None.

    Returns the refund amount as Money (goods plus regional tax, rounded half-up once).
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    refunded = order.meta.setdefault("refunded_qty", {})
    lines = {li.sku: li for li in order.items}

    # Work out what to refund, checking everything before changing any state.
    if items is None:
        to_refund = {li.sku: li.qty - refunded.get(li.sku, 0) for li in order.items}
        to_refund = {sku: q for sku, q in to_refund.items() if q > 0}
        if not to_refund:
            raise ValidationError(f"order {order_id!r} is already fully refunded")
    else:
        if not items:
            raise ValidationError("nothing to refund")
        to_refund = {}
        for sku, qty in items.items():
            if sku not in lines:
                raise ValidationError(f"{sku!r} is not on order {order_id!r}")
            if not isinstance(qty, int) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            remaining = lines[sku].qty - refunded.get(sku, 0)
            if qty > remaining:
                raise ValidationError(f"only {remaining} of {sku!r} left to refund")
            to_refund[sku] = qty

    goods = Money.zero()
    for sku, qty in to_refund.items():
        goods = goods + lines[sku].unit_price * qty
    tax = goods.times_rate(tax_rate(order.region))
    amount = goods + tax

    # Apply changes.
    for sku, qty in to_refund.items():
        refunded[sku] = refunded.get(sku, 0) + qty
        store.restock(sku, qty)

    fully = all(refunded.get(li.sku, 0) >= li.qty for li in order.items)
    order.status = "refunded" if fully else "partially_refunded"
    store.save_order(order)

    events.emit(
        "order.refunded",
        order_id=order.id,
        items=dict(to_refund),
        amount=amount.plain(),
        status=order.status,
    )
    return amount
