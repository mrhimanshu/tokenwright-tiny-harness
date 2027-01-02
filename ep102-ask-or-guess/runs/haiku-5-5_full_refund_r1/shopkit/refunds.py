"""Refunds: refund a whole order or part of one, putting the goods back into stock."""
from . import events
from .errors import ValidationError
from .money import total
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund an order.

    items=None refunds everything still refundable and returns the amount refunded.
    items={sku: qty} refunds those units plus their share of tax (goods x region
    rate, rounded half-up) and returns that Money amount.
    Raises NotFound for an unknown order, ValidationError for bad or excess quantities.
    """
    order = store.get_order(order_id)

    ordered = {}
    unit_price = {}
    for li in order.items:
        ordered[li.sku] = ordered.get(li.sku, 0) + li.qty
        unit_price[li.sku] = li.unit_price
    already = order.refunded_qty

    def remaining(sku):
        return ordered[sku] - already.get(sku, 0)

    # Validate everything before changing anything.
    if items is None:
        to_refund = {sku: remaining(sku) for sku in ordered if remaining(sku) > 0}
        if not to_refund:
            raise ValidationError(f"order {order_id} has nothing left to refund")
    else:
        if not isinstance(items, dict) or not items:
            raise ValidationError("items must be a non-empty {sku: qty} mapping")
        to_refund = {}
        for sku, qty in items.items():
            if sku not in ordered:
                raise ValidationError(f"{sku!r} is not on order {order_id}")
            if not isinstance(qty, int) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            if qty > remaining(sku):
                raise ValidationError(f"only {remaining(sku)} of {sku!r} left to refund")
            to_refund[sku] = qty

    for sku in to_refund:
        store.get_product(sku)  # make sure stock can be put back before mutating anything

    rate = tax_rate(order.region)
    goods = total(unit_price[sku] * qty for sku, qty in to_refund.items())
    fully = all(remaining(sku) - to_refund.get(sku, 0) == 0 for sku in ordered)
    if fully:
        # Final refund settles the remainder so refunds add up exactly to order.total.
        tax = order.tax - order.refunded_tax
    else:
        tax = goods.times_rate(rate)
    amount = goods + tax

    for sku, qty in to_refund.items():
        already[sku] = already.get(sku, 0) + qty
        store.restock(sku, qty)
    order.refunded_tax = order.refunded_tax + tax
    order.status = "refunded" if fully else "partially_refunded"
    store.save_order(order)
    events.emit("order.refunded", order_id=order.id, amount=amount.plain())
    return amount
