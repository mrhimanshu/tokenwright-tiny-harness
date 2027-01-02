"""Refunds: give back some or all units of an order.

Refund amount = refunded goods + sales tax on those goods at the order's regional rate.
Refunded units go back into stock. Remaining refundable state is tracked in order.meta.
"""
from . import events
from .errors import ValidationError
from .money import Money
from .pricing import tax_rate

_BLOCKED_STATUSES = ("cancelled", "refunded")


def _refunded_qty(order):
    return dict(order.meta.get("refunded_qty", {}))


def refund(store, order_id, items=None):
    """Refund `items` ({sku: qty}) from an order, or everything still left on it if items is None.

    Returns the refunded Money amount (goods + tax).
    """
    order = store.get_order(order_id)
    if order.status in _BLOCKED_STATUSES:
        raise ValidationError(f"order {order_id!r} is {order.status}, nothing to refund")

    bought = {}
    for li in order.items:
        bought[li.sku] = bought.get(li.sku, 0) + li.qty
    prices = {li.sku: li.unit_price for li in order.items}
    already = _refunded_qty(order)
    remaining = {sku: bought[sku] - already.get(sku, 0) for sku in bought}

    if items is None:
        to_refund = {sku: q for sku, q in remaining.items() if q > 0}
    else:
        if not items:
            raise ValidationError("nothing to refund")
        to_refund = {}
        for sku, qty in items.items():
            if sku not in bought:
                raise ValidationError(f"{sku!r} is not on order {order_id!r}")
            if not isinstance(qty, int) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            if qty > remaining[sku]:
                raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")
            to_refund[sku] = qty

    if not to_refund:
        raise ValidationError(f"order {order_id!r} has nothing left to refund")

    goods = Money.zero()
    for sku, qty in to_refund.items():
        goods = goods + prices[sku] * qty
    rate = tax_rate(order.region)
    amount_due = goods + goods.times_rate(rate)

    fully_refunded = all(remaining[sku] - to_refund.get(sku, 0) == 0 for sku in remaining)
    if fully_refunded:
        # Final refund: return exactly what is left so the books match order.total.
        already_cents = order.meta.get("refunded_cents", 0)
        amount = Money(order.total.cents - already_cents)
    else:
        amount = amount_due

    for sku, qty in to_refund.items():
        store.restock(sku, qty)
        already[sku] = already.get(sku, 0) + qty
    order.meta["refunded_qty"] = already
    order.meta["refunded_cents"] = order.meta.get("refunded_cents", 0) + amount.cents
    order.status = "refunded" if fully_refunded else "partially_refunded"
    store.save_order(order)

    events.emit(
        "order.refunded",
        order_id=order.id,
        amount=amount.plain(),
        items=dict(to_refund),
        status=order.status,
    )
    return amount
