from decimal import Decimal

from . import events
from .errors import ValidationError
from .money import Money, total


def refund(store, order_id, items=None):
    """Refund an order and return the Money given back, tax included.

    items is {sku: qty} for a partial refund; None refunds whatever is left.
    Refunded units go back into stock. Quantities refunded so far are kept in
    order.meta["refunded"], so an order can be refunded in several steps.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")
    done = order.meta.get("refunded", {})
    left = {li.sku: li.qty - done.get(li.sku, 0) for li in order.items}
    if not any(left.values()):
        raise ValidationError(f"order {order_id!r} is already fully refunded")

    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty}
    elif not items:
        raise ValidationError("no items to refund")
    # Check everything before changing anything.
    for sku, qty in items.items():
        if sku not in left:
            raise ValidationError(f"{sku!r} is not in order {order_id!r}")
        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left[sku]:
            raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    refunded = dict(done)
    for sku, qty in items.items():
        refunded[sku] = refunded.get(sku, 0) + qty
    amount = _paid_for(order, refunded) - _paid_for(order, done)

    fully = all(refunded.get(li.sku, 0) == li.qty for li in order.items)
    order.meta["refunded"] = refunded
    order.status = "refunded" if fully else "partially_refunded"
    store.save_order(order)
    for sku, qty in items.items():
        store.restock(sku, qty)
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
    """What the customer paid for these quantities, with their share of the order's tax.

    The share comes from the tax actually charged, not today's rate. Refunds are
    differences of this running figure, so they always add up to order.total.
    """
    subtotal = total(li.unit_price * quantities.get(li.sku, 0) for li in order.items)
    if not order.subtotal.cents:
        return subtotal
    share = Decimal(order.tax.cents * subtotal.cents) / order.subtotal.cents
    return subtotal + Money(1).times_rate(share)
