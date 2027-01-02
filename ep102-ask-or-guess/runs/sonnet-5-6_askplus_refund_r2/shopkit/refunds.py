"""Refunds for support. Records the refund and restocks; it does not move any money itself."""
from . import events
from .errors import ValidationError
from .money import Money, total
from .pricing import tax_rate


def refunded_amount(order):
    """Money refunded on this order so far, tax included."""
    return order.meta.get("refunded", Money.zero())


def refund(store, order_id, items=None):
    """Refund {sku: qty} from an order (None means everything left). Returns the Money refunded.

    Tax is worked out on the goods in this refund and rounded half-up once. Checkout rounds
    tax per line, so that can drift from what was charged by a few cents. To correct for it,
    a refund never exceeds what is left of order.total, and the refund that returns the last
    unit pays out exactly what is left.
    """
    order = store.get_order(order_id)
    if order.status not in ("placed", "partially_refunded"):
        raise ValidationError(f"order {order_id!r} is {order.status}, it can't be refunded")

    lines = {li.sku: li for li in order.items}
    done = order.meta.get("refunded_qty", {})
    left = {sku: li.qty - done.get(sku, 0) for sku, li in lines.items()}

    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty}
    if not items:
        raise ValidationError("nothing to refund")
    for sku, qty in items.items():
        if sku not in lines:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if type(qty) is not int or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left[sku]:
            raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")
        store.get_product(sku)  # fail before changing anything

    remaining = order.total - refunded_amount(order)
    complete = sum(items.values()) == sum(left.values())
    if complete:
        amount = remaining
    else:
        goods = total(lines[sku].unit_price * qty for sku, qty in items.items())
        amount = min(goods + goods.times_rate(tax_rate(order.region)), remaining)

    order.meta["refunded_qty"] = {**done, **{sku: done.get(sku, 0) + qty for sku, qty in items.items()}}
    order.meta["refunded"] = refunded_amount(order) + amount
    order.status = "refunded" if complete else "partially_refunded"
    store.save_order(order)
    for sku, qty in items.items():
        store.restock(sku, qty)
    events.emit("order.refunded", order_id=order.id, amount=amount.plain())
    return amount
