"""Refunds: return some or all of an order's items to the customer.

Refunded quantities are tracked per SKU in ``order.meta["refunded"]`` so that
repeat refunds are capped at what was originally ordered.
"""
from decimal import Decimal

from . import events
from .errors import ValidationError
from .money import total
from .pricing import tax_rate

REFUNDABLE_STATUSES = ("placed", "partially_refunded")


def refund(store, order_id, items=None):
    """Refund ``items`` ({sku: qty}) from an order, or everything still left if None.

    Refunded units are restocked. Returns the refunded amount (goods + tax) as Money.
    Shopkit only updates its own records and emits ``order.refunded``; it does not
    call a payment provider.
    """
    order = store.get_order(order_id)
    if order.status not in REFUNDABLE_STATUSES:
        raise ValidationError(f"order {order_id!r} can't be refunded (status {order.status!r})")

    ordered = {}
    unit_price = {}
    for li in order.items:
        ordered[li.sku] = ordered.get(li.sku, 0) + li.qty
        unit_price.setdefault(li.sku, li.unit_price)

    refunded = order.meta.setdefault("refunded", {})
    remaining = {sku: qty - refunded.get(sku, 0) for sku, qty in ordered.items()}

    if items is None:
        request = {sku: qty for sku, qty in remaining.items() if qty > 0}
        if not request:
            raise ValidationError(f"order {order_id!r} has nothing left to refund")
    else:
        if not items:
            raise ValidationError("no items given to refund")
        request = {}
        for sku, qty in items.items():
            if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            if sku not in ordered:
                raise ValidationError(f"{sku!r} is not on order {order_id!r}")
            if qty > remaining[sku]:
                raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")
            request[sku] = qty

    goods = total(unit_price[sku] * qty for sku, qty in request.items())
    tax = goods.times_rate(Decimal(str(tax_rate(order.region))))
    amount = goods + tax

    # All checks passed; apply the changes.
    for sku, qty in request.items():
        refunded[sku] = refunded.get(sku, 0) + qty
        store.restock(sku, qty)

    fully = all(refunded.get(sku, 0) == qty for sku, qty in ordered.items())
    order.status = "refunded" if fully else "partially_refunded"
    store.save_order(order)
    events.emit("order.refunded", order_id=order_id, amount=amount.plain(), items=dict(request))
    return amount
