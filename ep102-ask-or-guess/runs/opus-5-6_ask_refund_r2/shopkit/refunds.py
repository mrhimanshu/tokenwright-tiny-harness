"""Full and partial refunds, used by support."""
from . import events
from .errors import ValidationError
from .money import Money, total
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund items {sku: qty}, or everything not yet refunded if items is None.

    Puts the units back into stock and returns the refunded amount (tax included) as Money.
    Progress is kept in order.meta["refunded"] as plain ints: {"qty": {sku: n}, "tax_cents": n}.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")
    done = order.meta.get("refunded", {"qty": {}, "tax_cents": 0})
    lines = {li.sku: li for li in order.items}
    left = {sku: li.qty - done["qty"].get(sku, 0) for sku, li in lines.items()}

    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty > 0}
        if not items:
            raise ValidationError(f"order {order_id!r} is already fully refunded")
    elif not items:
        raise ValidationError("no items to refund")

    # Check everything before changing anything, so a bad request leaves no partial refund.
    for sku, qty in items.items():
        if sku not in lines:
            raise ValidationError(f"{sku!r} is not in order {order_id!r}")
        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left[sku]:
            raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    subtotal = total(lines[sku].unit_price * qty for sku, qty in items.items())
    tax_left = order.tax - Money(done["tax_cents"])
    fully_refunded = all(items.get(sku, 0) == qty for sku, qty in left.items())
    if fully_refunded:
        # The last refund takes the remaining tax, so refunds add up to exactly order.total.
        tax = tax_left
    else:
        tax = min(subtotal.times_rate(tax_rate(order.region)), tax_left)
    amount = subtotal + tax

    qty_done = dict(done["qty"])
    for sku, qty in items.items():
        qty_done[sku] = qty_done.get(sku, 0) + qty
    order.meta["refunded"] = {"qty": qty_done, "tax_cents": done["tax_cents"] + tax.cents}
    if fully_refunded:
        order.status = "refunded"
    store.save_order(order)
    for sku, qty in items.items():
        store.restock(sku, qty)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        items=dict(items),
        amount=amount.plain(),
    )
    return amount
