from . import events
from .errors import ValidationError
from .money import Money, total
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund all of an order, or part of it with items {sku: qty}. Returns the Money refunded.

    Whatever completes the refund pays out the rest of order.total, so refunds always add
    up to exactly what the customer was charged, whatever the per-refund tax rounding did.

    Progress is kept in order.meta: "refunded_items" {sku: qty} and "refunded_cents".
    """
    order = store.get_order(order_id)
    lines = {li.sku: li for li in order.items}
    done = order.meta.get("refunded_items", {})
    left = {sku: li.qty - done.get(sku, 0) for sku, li in lines.items()}

    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty > 0}
        if not items:
            raise ValidationError(f"order {order_id!r} is already fully refunded")
    elif not items:
        raise ValidationError("no items to refund")

    # Check everything before changing anything, so a bad request has no effect.
    for sku, qty in items.items():
        if sku not in lines:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left[sku]:
            raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    refunded = Money(order.meta.get("refunded_cents", 0))
    amount = order.total - refunded
    complete = all(items.get(sku, 0) == qty for sku, qty in left.items())
    if not complete:
        goods = total(lines[sku].unit_price * qty for sku, qty in items.items())
        # Rounding up on many small refunds must never pay out more than was charged.
        amount = min(goods + goods.times_rate(tax_rate(order.region)), amount)

    for sku, qty in items.items():
        store.restock(sku, qty)
    order.meta["refunded_items"] = {**done, **{sku: done.get(sku, 0) + qty for sku, qty in items.items()}}
    order.meta["refunded_cents"] = (refunded + amount).cents
    order.status = "refunded" if complete else "partially_refunded"
    store.save_order(order)
    events.emit("order.refunded", order_id=order.id, amount=amount.plain(), items=dict(items))
    return amount
