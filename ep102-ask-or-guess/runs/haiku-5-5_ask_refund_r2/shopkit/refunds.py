"""Refunds: return some or all of an order's units to the customer."""
from . import events
from .errors import ValidationError
from .money import Money
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund `items` ({sku: qty}) from an order, or everything still outstanding if items is None.

    The refund amount is the goods value plus each line's share of tax at the order's
    regional rate. Refunded units go back into stock. Order status becomes
    "partially_refunded" or "refunded". Returns the refund amount as Money.
    """
    order = store.get_order(order_id)
    if order.status == "refunded":
        raise ValidationError(f"order {order_id!r} is already fully refunded")

    refunded_qty = order.meta.setdefault("refunded_qty", {})
    lines = {li.sku: li for li in order.items}
    remaining = {sku: li.qty - refunded_qty.get(sku, 0) for sku, li in lines.items()}

    if items is None:
        request = {sku: qty for sku, qty in remaining.items() if qty > 0}
    else:
        request = {}
        for sku, qty in items.items():
            if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            if sku not in lines:
                raise ValidationError(f"{sku!r} is not on order {order_id!r}")
            if qty > remaining[sku]:
                raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")
            request[sku] = qty

    if not request:
        raise ValidationError(f"nothing left to refund on order {order_id!r}")

    # Everything is validated; compute the amount before changing any state.
    rate = tax_rate(order.region)
    goods = Money.zero()
    tax = Money.zero()
    for sku, qty in request.items():
        amount = lines[sku].unit_price * qty
        goods = goods + amount
        tax = tax + amount.times_rate(rate)

    fully_refunded = all(remaining[sku] - request.get(sku, 0) == 0 for sku in remaining)
    refunded_tax = order.meta.get("refunded_tax_cents", 0)
    if fully_refunded:
        # Settle the last refund against the tax actually charged so that the
        # refunds add up exactly to order.total.
        tax = order.tax - Money(refunded_tax)

    amount = goods + tax

    for sku, qty in request.items():
        store.restock(sku, qty)
        refunded_qty[sku] = refunded_qty.get(sku, 0) + qty
    order.meta["refunded_tax_cents"] = refunded_tax + tax.cents
    order.status = "refunded" if fully_refunded else "partially_refunded"
    store.save_order(order)

    events.emit(
        "order.refunded",
        order_id=order_id,
        items=dict(request),
        amount=amount.plain(),
        status=order.status,
    )
    return amount
