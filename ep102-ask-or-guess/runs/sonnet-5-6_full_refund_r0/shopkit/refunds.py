"""Refunds for support."""
from . import events
from .errors import ValidationError
from .money import Money, total
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund items {sku: qty} of an order, or everything left if items is None.

    Returns the Money to give back. A partial refund is the goods plus tax on them.
    The refund that completes an order returns whatever is left of order.total,
    so that all refunds together add up to exactly what was charged.
    """
    order = store.get_order(order_id)
    lines = {li.sku: li for li in order.items}
    done = order.meta.get("refunded_qty", {})
    left = {sku: li.qty - done.get(sku, 0) for sku, li in lines.items()}

    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty}
    if not items:
        raise ValidationError(f"nothing to refund on order {order_id!r}")
    # check every line before changing anything
    for sku, qty in items.items():
        if sku not in lines:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left[sku]:
            raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")

    complete = all(items.get(sku, 0) == qty for sku, qty in left.items())
    refunded = Money(order.meta.get("refunded_cents", 0))
    remaining = order.total - refunded
    if complete:
        amount = remaining
    else:
        goods = total(lines[sku].unit_price * qty for sku, qty in items.items())
        # rounding across several partial refunds must never exceed what was charged
        amount = min(goods + goods.times_rate(tax_rate(order.region)), remaining)

    order.meta["refunded_qty"] = {sku: done.get(sku, 0) + items.get(sku, 0) for sku in lines}
    order.meta["refunded_cents"] = (refunded + amount).cents
    order.status = "refunded" if complete else "partially_refunded"
    store.save_order(order)
    for sku, qty in items.items():
        store.restock(sku, qty)  # also emits stock.restocked
    events.emit("order.refunded", order_id=order.id, amount=amount.plain())
    return amount
