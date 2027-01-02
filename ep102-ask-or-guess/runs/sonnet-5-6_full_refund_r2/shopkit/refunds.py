"""Full and partial refunds for support."""
from . import events
from .errors import ValidationError
from .money import Money, total
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund all (items=None) or part ({sku: qty}) of an order and return the Money refunded.

    A partial refund is the goods plus tax on them, rounded half-up. Whichever refund
    returns the last unit pays exactly what is left of order.total, so rounding can
    never make the refunds add up to more or less than the order total.
    """
    order = store.get_order(order_id)
    bought = {li.sku: li for li in order.items}
    done = order.meta.get("refunded_qty", {})
    left = {sku: li.qty - done.get(sku, 0) for sku, li in bought.items()}

    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty}
    if not items:
        raise ValidationError(f"nothing to refund on order {order_id!r}")
    # Check every line before changing anything, so a bad request has no effect.
    for sku, qty in items.items():
        if sku not in bought:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left[sku]:
            raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    already = Money(order.meta.get("refunded_cents", 0))
    remaining = order.total - already
    complete = all(items.get(sku, 0) == qty for sku, qty in left.items())
    if complete:
        amount = remaining
    else:
        goods = total(bought[sku].unit_price * qty for sku, qty in items.items())
        amount = min(goods + goods.times_rate(tax_rate(order.region)), remaining)

    for sku, qty in items.items():
        store.restock(sku, qty)
    order.meta["refunded_qty"] = {**done, **{sku: done.get(sku, 0) + qty for sku, qty in items.items()}}
    order.meta["refunded_cents"] = (already + amount).cents
    order.status = "refunded" if complete else "partially_refunded"
    store.save_order(order)
    events.emit("order.refunded", order_id=order.id, amount=amount.plain())
    return amount
