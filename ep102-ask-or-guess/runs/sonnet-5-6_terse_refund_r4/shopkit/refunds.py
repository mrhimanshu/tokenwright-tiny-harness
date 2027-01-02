"""Refunds for support: whole orders or some of the items on them."""
from . import events
from .errors import ValidationError
from .money import Money, total


def refund(store, order_id, items=None):
    """Refund items {sku: qty} from an order and return the Money to give back.

    items=None refunds everything not refunded yet. The amount is based on what the
    order was charged (current prices and tax rates don't matter), including tax.

    This records the refund only: it does not move money or put stock back.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    lines = {li.sku: li for li in order.items}
    done = order.meta.get("refunded_qty", {})
    left = {sku: li.qty - done.get(sku, 0) for sku, li in lines.items()}

    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty}
        if not items:
            raise ValidationError(f"order {order_id!r} is already fully refunded")
    elif not items:
        raise ValidationError("no items to refund")

    for sku, qty in items.items():
        if sku not in lines:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left[sku]:
            raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")

    new_done = {sku: done.get(sku, 0) + items.get(sku, 0) for sku in lines}
    before = total(lines[sku].unit_price * qty for sku, qty in done.items())
    after = total(lines[sku].unit_price * qty for sku, qty in new_done.items())
    # Difference of running totals, so partial refunds add up to exactly order.tax.
    tax = _tax_share(order, after) - _tax_share(order, before)
    amount = after - before + tax

    order.meta["refunded_qty"] = new_done
    full = all(new_done[sku] == li.qty for sku, li in lines.items())
    order.status = "refunded" if full else "partially_refunded"
    store.save_order(order)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        amount=amount.plain(),
        items=dict(items),
        full=full,
    )
    return amount


def _tax_share(order, subtotal):
    """The part of the charged tax that belongs to `subtotal`, rounded half-up."""
    whole = order.subtotal.cents
    if not whole:
        return Money.zero()
    return Money((2 * order.tax.cents * subtotal.cents + whole) // (2 * whole))
