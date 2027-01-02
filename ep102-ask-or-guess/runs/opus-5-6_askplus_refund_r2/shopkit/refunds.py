from . import events
from .errors import ValidationError
from .money import Money, total
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund {sku: qty} from an order, or everything not yet refunded if items is None.

    Returns the Money refunded (goods plus tax). Refunded units go back into stock.
    Progress is kept in order.meta as "refunded_items" ({sku: qty}) and "refunded_cents".
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    done = order.meta.get("refunded_items", {})
    lines = {li.sku: li for li in order.items}
    left = {sku: li.qty - done.get(sku, 0) for sku, li in lines.items()}
    if not any(left.values()):
        raise ValidationError(f"order {order_id!r} is already fully refunded")

    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty}
    _validate(items, left)
    for sku in items:
        store.get_product(sku)  # fail before changing anything if we can't restock it

    left = {sku: qty - items.get(sku, 0) for sku, qty in left.items()}
    fully_refunded = not any(left.values())
    already_paid = Money(order.meta.get("refunded_cents", 0))
    balance = order.total - already_paid
    if fully_refunded:
        # Pay the exact balance so rounding never makes refunds differ from the amount charged.
        amount = balance
    else:
        goods = total(lines[sku].unit_price * qty for sku, qty in items.items())
        amount = min(goods + goods.times_rate(tax_rate(order.region)), balance)

    order.meta["refunded_items"] = {sku: li.qty - left[sku] for sku, li in lines.items() if li.qty > left[sku]}
    order.meta["refunded_cents"] = (already_paid + amount).cents
    order.status = "refunded" if fully_refunded else "partially_refunded"
    store.save_order(order)
    for sku, qty in items.items():
        store.restock(sku, qty)
    events.emit(
        "order.refunded", order_id=order.id, amount=amount.plain(), items=dict(items), status=order.status
    )
    return amount


def _validate(items, left):
    if not isinstance(items, dict) or not items:
        raise ValidationError("items must be a non-empty {sku: qty} dict")
    for sku, qty in items.items():
        if sku not in left:
            raise ValidationError(f"{sku!r} is not on this order")
        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left[sku]:
            raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")
