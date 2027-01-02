from . import events
from .errors import ValidationError
from .money import Money, total
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund an order and return the Money to give back.

    items=None refunds everything still refundable; items={sku: qty} refunds part of the order.
    Progress is kept in order.meta as "refunded_items" {sku: qty} and "refunded_cents".
    """
    order = store.get_order(order_id)
    lines = {li.sku: li for li in order.items}
    done = dict(order.meta.get("refunded_items", {}))
    left = {sku: li.qty - done.get(sku, 0) for sku, li in lines.items()}
    balance = order.total - Money(order.meta.get("refunded_cents", 0))

    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty > 0}
        if not items:
            raise ValidationError(f"order {order_id!r} is already fully refunded")
        amount = balance
    else:
        if not items:
            raise ValidationError("no items to refund")
        for sku, qty in items.items():
            if sku not in lines:
                raise ValidationError(f"{sku!r} is not on order {order_id!r}")
            if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
                raise ValidationError(f"bad quantity for {sku!r}")
            if qty > left[sku]:
                raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")
        goods = total(lines[sku].unit_price * qty for sku, qty in items.items())
        # Separately rounded tax shares can add up to more than was charged; never pay that out.
        amount = min(goods + goods.times_rate(tax_rate(order.region)), balance)

    for sku in items:
        store.get_product(sku)  # fail before changing anything

    for sku, qty in items.items():
        store.restock(sku, qty)
        done[sku] = done.get(sku, 0) + qty
    order.meta["refunded_items"] = done
    order.meta["refunded_cents"] = order.total.cents - (balance - amount).cents
    fully_refunded = all(done.get(sku, 0) == li.qty for sku, li in lines.items())
    order.status = "refunded" if fully_refunded else "partially_refunded"
    store.save_order(order)
    events.emit("order.refunded", order_id=order.id, amount=amount.plain())
    return amount
