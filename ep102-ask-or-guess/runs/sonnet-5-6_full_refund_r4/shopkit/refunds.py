"""Refunds for support."""
from . import events
from .errors import ValidationError
from .money import Money, total
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund items {sku: qty} of an order, or everything still refundable if None.

    Returns the Money to give back and puts the units back into stock.
    All refunds on an order together never exceed order.total, and the refund
    that returns the last unit pays out exactly what is left of it.
    """
    order = store.get_order(order_id)
    lines = {li.sku: li for li in order.items}
    done = order.meta.get("refunded_qty", {})
    left = {sku: li.qty - done.get(sku, 0) for sku, li in lines.items()}

    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty}
    if not items:
        raise ValidationError(f"nothing to refund on order {order_id!r}")
    for sku, qty in items.items():
        if sku not in lines:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left[sku]:
            raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")
        store.get_product(sku)  # fail before changing anything

    already = order.meta.get("refunded_total", Money.zero())
    remaining = order.total - already
    complete = all(items.get(sku, 0) == qty for sku, qty in left.items())
    if complete:
        amount = remaining
    else:
        goods = total(lines[sku].unit_price * qty for sku, qty in items.items())
        amount = min(goods + goods.times_rate(tax_rate(order.region)), remaining)

    for sku, qty in items.items():
        store.restock(sku, qty)
    order.meta["refunded_qty"] = {**done, **{sku: done.get(sku, 0) + qty for sku, qty in items.items()}}
    order.meta["refunded_total"] = already + amount
    order.status = "refunded" if complete else "partially_refunded"
    store.save_order(order)
    events.emit("order.refunded", order_id=order.id, amount=amount.plain())
    return amount
