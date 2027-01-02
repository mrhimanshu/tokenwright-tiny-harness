from . import events
from .errors import ValidationError
from .money import Money, total


def refund(store, order_id, items=None):
    """Refund an order, fully or in part, and return the Money to give back.

    items is {sku: qty}, like the checkout cart; None means everything not yet refunded.
    An order can be refunded in several steps. Refunded units go back into stock.
    Each refund is recorded in order.meta["refunds"] as {"items": {sku: qty}, "amount": Money}.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    refunds = order.meta.get("refunds", [])
    before = {li.sku: sum(r["items"].get(li.sku, 0) for r in refunds) for li in order.items}
    left = {li.sku: li.qty - before[li.sku] for li in order.items}

    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty}
        if not items:
            raise ValidationError(f"order {order_id!r} is already fully refunded")
    elif not isinstance(items, dict) or not items:
        raise ValidationError("items must be a non-empty {sku: qty}")

    # Check everything before changing anything.
    for sku, qty in items.items():
        if sku not in left:
            raise ValidationError(f"{sku!r} is not in order {order_id!r}")
        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left[sku]:
            raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    after = {sku: qty + items.get(sku, 0) for sku, qty in before.items()}
    amount = _value_of(order, after) - _value_of(order, before)

    order.meta["refunds"] = refunds + [{"items": dict(items), "amount": amount}]
    fully_refunded = all(after[li.sku] == li.qty for li in order.items)
    order.status = "refunded" if fully_refunded else "partially_refunded"
    store.save_order(order)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        items=dict(items),
        amount=amount.plain(),
    )
    for sku, qty in items.items():
        store.restock(sku, qty)
    return amount


def _value_of(order, quantities):
    """Price plus tax share of these quantities.

    Tax is a share of the tax actually charged, rounded half-up. Refunds are differences
    of these running values, so partial refunds always add up to exactly order.total.
    """
    goods = total(li.unit_price * quantities[li.sku] for li in order.items)
    if not order.subtotal.cents:
        return goods
    whole = order.subtotal.cents
    tax = (2 * order.tax.cents * goods.cents + whole) // (2 * whole)
    return goods + Money(tax)
