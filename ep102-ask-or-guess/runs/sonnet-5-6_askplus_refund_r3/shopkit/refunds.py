"""Order refunds for support.

This records the refund and announces it with `order.refunded`; it does not move money.
"""
from datetime import datetime, timezone

from . import events
from .errors import ValidationError
from .money import total
from .pricing import tax_rate


def refund(store, order_id, items=None, *, restock=True, now=None):
    """Refund items {sku: qty} of an order, or everything left if items is None.

    A partial refund is goods plus tax on those goods, rounded half-up. The refund
    that completes an order is whatever is left of order.total, so the refunds
    always add up to exactly what was charged.

    Pass restock=False if the goods can't be sold again. Returns the Money refunded.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    history = order.meta.get("refunds", [])
    left = {li.sku: li.qty for li in order.items}
    for earlier in history:
        for sku, qty in earlier["items"].items():
            left[sku] -= qty
    left = {sku: qty for sku, qty in left.items() if qty}
    if not left:
        raise ValidationError(f"order {order_id!r} is already fully refunded")

    if items is None:
        items = left
    if not items:
        raise ValidationError("nothing to refund")
    for sku, qty in items.items():
        if type(qty) is not int or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left.get(sku, 0):
            raise ValidationError(f"only {left.get(sku, 0)} of {sku!r} left to refund")
    items = dict(items)

    remaining = order.total - total(r["amount"] for r in history)
    completes = items == left
    if completes:
        amount = remaining
    else:
        prices = {li.sku: li.unit_price for li in order.items}
        goods = total(prices[sku] * qty for sku, qty in items.items())
        # never give back more than is left of what was charged
        amount = min(goods + goods.times_rate(tax_rate(order.region)), remaining)

    if restock:
        for sku, qty in items.items():
            store.restock(sku, qty)
    status = "refunded" if completes else "partially_refunded"
    order.meta["refunds"] = history + [
        {"items": items, "amount": amount, "restocked": restock, "at": now or datetime.now(timezone.utc)}
    ]
    order.status = status
    store.save_order(order)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        amount=amount.plain(),
        items=dict(items),
        restocked=restock,
        status=status,
    )
    return amount
