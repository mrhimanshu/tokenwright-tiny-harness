"""Full and partial refunds of placed orders."""
from . import events
from .errors import ValidationError
from .money import Money, total
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund an order, or part of it ({sku: qty}), and return the Money to pay back.

    The refund that leaves nothing refundable pays whatever is left of order.total,
    so the refunds of an order always add up to exactly what was charged.
    """
    order = store.get_order(order_id)
    refunded_qty = order.meta.get("refunded_qty", {})
    refunded = order.meta.get("refunded", Money.zero())

    lines = {li.sku: li for li in order.items}
    left = {sku: li.qty - refunded_qty.get(sku, 0) for sku, li in lines.items()}
    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty}
    if not items:
        raise ValidationError(f"nothing to refund on order {order_id!r}")

    # Check every line before changing anything.
    for sku, qty in items.items():
        if sku not in lines:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left[sku]:
            raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    everything = all(items.get(sku, 0) == qty for sku, qty in left.items())
    remaining = order.total - refunded
    if everything:
        amount = remaining
    else:
        goods = total(lines[sku].unit_price * qty for sku, qty in items.items())
        amount = min(goods + goods.times_rate(tax_rate(order.region)), remaining)

    for sku, qty in items.items():
        store.restock(sku, qty)
    order.meta["refunded_qty"] = {**refunded_qty, **{s: refunded_qty.get(s, 0) + q for s, q in items.items()}}
    order.meta["refunded"] = refunded + amount
    order.status = "refunded" if everything else "partially_refunded"
    store.save_order(order)
    events.emit("order.refunded", order_id=order.id, amount=amount.plain())
    return amount
