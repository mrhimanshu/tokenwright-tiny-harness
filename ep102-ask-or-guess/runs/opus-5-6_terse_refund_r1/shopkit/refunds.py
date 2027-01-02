from decimal import Decimal

from . import events
from .errors import ValidationError
from .money import Money, total


def refund(store, order_id, items=None):
    """Refund all or part of an order and return the Money refunded, tax included.

    items is {sku: qty}; None refunds everything not refunded yet. Refunded
    quantities are kept in order.meta["refunded_items"]. Stock is not changed:
    a refund doesn't mean the goods came back (use store.restock when they do).
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")
    already = order.meta.get("refunded_items", {})
    remaining = {li.sku: li.qty - already.get(li.sku, 0) for li in order.items}
    if not any(remaining.values()):
        raise ValidationError(f"order {order_id!r} is already fully refunded")

    if items is None:
        items = {sku: qty for sku, qty in remaining.items() if qty}
    if not items:
        raise ValidationError("no items to refund")
    for sku, qty in items.items():
        if sku not in remaining:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > remaining[sku]:
            raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")

    refunded = dict(already)
    for sku, qty in items.items():
        refunded[sku] = refunded.get(sku, 0) + qty
    amount = _value(order, refunded) - _value(order, already)

    order.meta["refunded_items"] = refunded
    if all(refunded.get(li.sku, 0) == li.qty for li in order.items):
        order.status = "refunded"
    store.save_order(order)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        items=dict(items),
        amount=amount.plain(),
    )
    return amount


def _value(order, quantities):
    """What the customer paid for these quantities, with their share of the tax charged.

    refund() takes differences of this running value, so rounding never makes a
    series of partial refunds add up to more or less than order.total.
    """
    subtotal = total(li.unit_price * quantities.get(li.sku, 0) for li in order.items)
    if subtotal == Money.zero():
        return subtotal
    return subtotal + order.tax.times_rate(Decimal(subtotal.cents) / order.subtotal.cents)
