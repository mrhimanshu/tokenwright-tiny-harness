from . import events
from .errors import ValidationError
from .money import Money, total
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund an order, or just items {sku: qty}, and return the Money to give back.

    What has been refunded so far is kept in order.meta: "refunded_items" {sku: qty}
    and "refunded_cents". Whichever refund finishes the order pays the remaining balance,
    so per-refund tax rounding never makes the refunds differ from order.total.
    """
    order = store.get_order(order_id)
    lines = {li.sku: li for li in order.items}
    refunded = dict(order.meta.get("refunded_items", {}))
    refundable = {sku: li.qty - refunded.get(sku, 0) for sku, li in lines.items()}

    if items is None:
        items = {sku: qty for sku, qty in refundable.items() if qty > 0}
    if not items:
        raise ValidationError(f"nothing to refund on order {order_id!r}")

    # Check everything before changing anything, so a bad request has no effect.
    for sku, qty in items.items():
        if sku not in lines:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > refundable[sku]:
            raise ValidationError(f"only {refundable[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    balance = order.total - Money(order.meta.get("refunded_cents", 0))
    complete = all(items.get(sku, 0) == qty for sku, qty in refundable.items())
    if complete:
        amount = balance
    else:
        goods = total(lines[sku].unit_price * qty for sku, qty in items.items())
        amount = min(goods + goods.times_rate(tax_rate(order.region)), balance)

    for sku, qty in items.items():
        refunded[sku] = refunded.get(sku, 0) + qty
    order.meta["refunded_items"] = refunded
    order.meta["refunded_cents"] = (order.total - balance + amount).cents
    order.status = "refunded" if complete else "partially_refunded"
    store.save_order(order)
    for sku, qty in items.items():
        store.restock(sku, qty)
    events.emit("order.refunded", order_id=order.id, amount=amount.plain())
    return amount
