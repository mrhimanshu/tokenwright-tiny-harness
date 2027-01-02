"""Full and partial refunds, used by support."""
from . import events
from .errors import ValidationError
from .money import Money, total


def refund(store, order_id, items=None):
    """Refund items {sku: qty} of an order, or everything not yet refunded if items is None.

    Returns the Money to give back, tax included. Refunded units go back into stock.
    Nothing changes if the request is invalid. This does not call the payment provider.
    """
    order = store.get_order(order_id)
    if order.status not in ("placed", "partially_refunded"):
        raise ValidationError(f"order {order_id} is {order.status} and cannot be refunded")

    refunded = order.meta.get("refunded", {})  # {sku: qty} refunded so far
    remaining = {li.sku: li.qty - refunded.get(li.sku, 0) for li in order.items}
    if items is None:
        items = {sku: qty for sku, qty in remaining.items() if qty}
    if not items:
        raise ValidationError("nothing to refund")
    for sku, qty in items.items():
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > remaining.get(sku, 0):
            raise ValidationError(f"only {remaining.get(sku, 0)} of {sku!r} left to refund on {order_id}")
        store.get_product(sku)  # fail before changing anything, not halfway through restocking

    after = {li.sku: refunded.get(li.sku, 0) + items.get(li.sku, 0) for li in order.items}
    amount = _paid_for(order, after) - _paid_for(order, refunded)
    full = all(after[li.sku] == li.qty for li in order.items)

    order.meta["refunded"] = after
    order.status = "refunded" if full else "partially_refunded"
    store.save_order(order)
    for sku, qty in items.items():
        store.restock(sku, qty)  # emits stock.restocked
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        amount=amount.plain(),
        items=dict(items),
        status=order.status,
    )
    return amount


def _paid_for(order, quantities):
    """What the customer paid for these units: price plus their share of the tax charged.

    Shares come from the stored order.tax, not the current rate. Refunds are taken as the
    difference between cumulative shares, so partial refunds add up to exactly order.total.
    """
    sub = total(li.unit_price * quantities.get(li.sku, 0) for li in order.items).cents
    whole = order.subtotal.cents
    tax = (2 * order.tax.cents * sub + whole) // (2 * whole) if whole else 0  # half-up
    return Money(sub + tax)
