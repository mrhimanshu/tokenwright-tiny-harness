"""Refunds: full or partial. Called by the support tool."""
from . import events
from .errors import ValidationError
from .money import total
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund an order.

    items=None refunds everything still refundable and returns the amount refunded
    (order total, less anything already refunded).
    items={sku: qty} refunds those units and returns their goods plus tax
    (goods x region tax rate, rounded half-up).
    Returns a Money.
    """
    order = store.get_order(order_id)  # NotFound if unknown
    rate = tax_rate(order.region)

    bought = {}
    unit_price = {}
    for li in order.items:
        bought[li.sku] = bought.get(li.sku, 0) + li.qty
        unit_price[li.sku] = li.unit_price

    def left(sku):
        return bought[sku] - order.refunded_qty.get(sku, 0)

    # Validate everything before changing any state.
    if items is None:
        to_refund = {sku: left(sku) for sku in bought if left(sku) > 0}
        if not to_refund:
            raise ValidationError(f"order {order_id} has nothing left to refund")
        amount = order.total - order.refunded_total
    else:
        if not items:
            raise ValidationError("no items given to refund")
        to_refund = {}
        for sku, qty in items.items():
            if sku not in bought:
                raise ValidationError(f"{sku!r} is not on order {order_id}")
            if not isinstance(qty, int) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            if qty > left(sku):
                raise ValidationError(f"only {left(sku)} of {sku!r} left to refund")
            store.get_product(sku)  # make sure restock can't fail halfway
            to_refund[sku] = qty
        goods = total(unit_price[sku] * qty for sku, qty in to_refund.items())
        amount = goods + goods.times_rate(rate)

    if items is None:
        for sku in to_refund:
            store.get_product(sku)

    for sku, qty in to_refund.items():
        store.restock(sku, qty)
        order.refunded_qty[sku] = order.refunded_qty.get(sku, 0) + qty
    order.refunded_total = order.refunded_total + amount

    fully = all(order.refunded_qty.get(sku, 0) == n for sku, n in bought.items())
    order.status = "refunded" if fully else "partially_refunded"
    store.save_order(order)

    events.emit("order.refunded", order_id=order.id, amount=amount.plain())
    return amount
