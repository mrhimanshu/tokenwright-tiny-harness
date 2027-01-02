from . import events
from .errors import ValidationError
from .money import total
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund items {sku: qty} of an order, or everything not yet refunded if items is None.

    Returns the Money refunded (goods plus tax) and puts the units back in stock.
    This records the refund; it does not move money at the payment provider.
    Refunded quantities accumulate in order.meta["refunded"].
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    lines = {li.sku: li for li in order.items}
    refunded = dict(order.meta.get("refunded", {}))
    remaining = {sku: li.qty - refunded.get(sku, 0) for sku, li in lines.items()}
    if not any(remaining.values()):
        raise ValidationError(f"order {order_id!r} is already fully refunded")

    if items is None:
        items = {sku: qty for sku, qty in remaining.items() if qty > 0}
    if not items:
        raise ValidationError("no items to refund")

    # Validate everything before changing anything.
    for sku, qty in items.items():
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if sku not in lines:
            raise ValidationError(f"{sku!r} is not in order {order_id!r}")
        if qty > remaining[sku]:
            raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")
        store.get_product(sku)  # must exist to be restocked

    goods = total(lines[sku].unit_price * qty for sku, qty in items.items())
    amount = goods + goods.times_rate(tax_rate(order.region))

    for sku, qty in items.items():
        refunded[sku] = refunded.get(sku, 0) + qty
        remaining[sku] -= qty
    order.meta["refunded"] = refunded
    order.status = "partially_refunded" if any(remaining.values()) else "refunded"
    store.save_order(order)
    for sku, qty in items.items():
        store.restock(sku, qty)
    events.emit("order.refunded", order_id=order.id, amount=amount.plain())
    return amount
