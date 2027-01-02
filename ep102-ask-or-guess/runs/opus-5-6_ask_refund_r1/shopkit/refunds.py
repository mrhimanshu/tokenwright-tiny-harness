from . import events
from .errors import ValidationError
from .money import total
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund items {sku: qty} of an order, or everything not yet refunded if items is None.

    Returns the Money refunded: goods plus the region's tax on them, rounded half-up once.
    Refunded units go back into stock. Quantities refunded so far are kept in
    order.meta["refunded"] as {sku: qty}.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    lines = {li.sku: li for li in order.items}
    refunded = dict(order.meta.get("refunded", {}))
    remaining = {sku: li.qty - refunded.get(sku, 0) for sku, li in lines.items()}

    if items is None:
        items = {sku: qty for sku, qty in remaining.items() if qty > 0}
        if not items:
            raise ValidationError(f"order {order_id!r} is already fully refunded")
    elif not items:
        raise ValidationError("no items to refund")

    # Validate everything before changing anything, so a bad request has no effect.
    for sku, qty in items.items():
        if sku not in lines:
            raise ValidationError(f"{sku!r} is not in order {order_id!r}")
        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > remaining[sku]:
            raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    goods = total(lines[sku].unit_price * qty for sku, qty in items.items())
    tax = goods.times_rate(tax_rate(order.region))
    amount = goods + tax

    for sku, qty in items.items():
        refunded[sku] = refunded.get(sku, 0) + qty
    order.meta["refunded"] = refunded
    store.save_order(order)
    for sku, qty in items.items():
        store.restock(sku, qty)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        items=dict(items),
        total=amount.plain(),
    )
    return amount
