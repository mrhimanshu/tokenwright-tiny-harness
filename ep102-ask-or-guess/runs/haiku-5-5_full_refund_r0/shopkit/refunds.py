"""Refunds for placed orders: full (items=None) or partial ({sku: qty})."""
from . import events
from .errors import ValidationError
from .money import Money
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund an order and return the Money refunded by this call.

    items=None refunds everything still refundable (returns the order total,
    less anything refunded earlier). items={sku: qty} refunds those units and
    returns their goods amount plus tax on the goods (rounded half-up).
    Refunded units go back into stock. Validation happens before any change.
    """
    order = store.get_order(order_id)
    refunded_qty = order.meta.setdefault("refunded_qty", {})
    refunded_cents = order.meta.get("refunded_cents", 0)

    bought, unit_price = {}, {}
    for li in order.items:
        bought[li.sku] = bought.get(li.sku, 0) + li.qty
        unit_price.setdefault(li.sku, li.unit_price)

    def left(sku):
        return bought[sku] - refunded_qty.get(sku, 0)

    if items is None:
        request = {sku: left(sku) for sku in bought if left(sku) > 0}
        if not request:
            raise ValidationError(f"order {order_id} has nothing left to refund")
    else:
        if not items:
            raise ValidationError("no items given to refund")
        request = {}
        for sku, qty in items.items():
            if sku not in bought:
                raise ValidationError(f"{sku!r} is not on order {order_id}")
            if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            if qty > left(sku):
                raise ValidationError(f"only {left(sku)} of {sku!r} left to refund")
            request[sku] = qty

    all_done = all(left(sku) - request.get(sku, 0) == 0 for sku in bought)

    if all_done:
        # Last refund on the order: return exactly what is left of the total so
        # refunds always add up to order.total despite per-line tax rounding.
        amount = order.total - Money(refunded_cents)
    else:
        rate = tax_rate(order.region)
        amount = Money.zero()
        for sku, qty in request.items():
            goods = unit_price[sku] * qty
            amount = amount + goods + goods.times_rate(rate)

    for sku, qty in request.items():
        store.restock(sku, qty)
        refunded_qty[sku] = refunded_qty.get(sku, 0) + qty
    order.meta["refunded_cents"] = refunded_cents + amount.cents
    order.status = "refunded" if all_done else "partially_refunded"
    store.save_order(order)
    events.emit("order.refunded", order_id=order.id, amount=amount.plain())
    return amount
