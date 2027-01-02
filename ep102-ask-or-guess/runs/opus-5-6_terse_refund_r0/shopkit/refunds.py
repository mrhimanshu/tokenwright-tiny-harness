from . import events
from .errors import ValidationError
from .money import Money, total


def refund(store, order_id, items=None):
    """Refund all or part of an order and return the Money to give back, tax included.

    items is {sku: qty}, like a cart; None means everything not refunded yet.
    Refunded quantities are kept in order.meta["refunded"]. Stock is not touched:
    a refund doesn't mean the goods came back (use store.restock when they do).
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    done = order.meta.get("refunded", {})
    remaining = {li.sku: li.qty - done.get(li.sku, 0) for li in order.items}
    if not any(remaining.values()):
        raise ValidationError(f"order {order_id!r} is already fully refunded")

    if items is None:
        items = {sku: qty for sku, qty in remaining.items() if qty}
    if not items:
        raise ValidationError("no items to refund")
    for sku, qty in items.items():
        if sku not in remaining:
            raise ValidationError(f"{sku!r} is not in order {order_id!r}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > remaining[sku]:
            raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")

    now_done = dict(done)
    for sku, qty in items.items():
        now_done[sku] = now_done.get(sku, 0) + qty
    # Difference of running totals, so partial refunds always add up to exactly order.total.
    amount = _value(order, now_done) - _value(order, done)

    order.meta["refunded"] = now_done
    if all(now_done.get(li.sku, 0) == li.qty for li in order.items):
        order.status = "refunded"
    store.save_order(order)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        items=dict(items),
        amount=amount.plain(),
    )
    return amount


def _value(order, quantities):
    """Price of the given quantities plus their share of the tax actually charged."""
    goods = total(li.unit_price * quantities.get(li.sku, 0) for li in order.items)
    if not order.subtotal.cents:
        return goods
    # order.tax * goods / subtotal, rounded half-up in integer cents
    tax = (2 * order.tax.cents * goods.cents + order.subtotal.cents) // (2 * order.subtotal.cents)
    return goods + Money(tax)
